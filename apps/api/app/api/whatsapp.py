"""Webhook de WhatsApp Business Platform — Eje 3.

Flujo entrante:
  1. GET /webhook -> verificacion inicial (Meta exige challenge)
  2. POST /webhook ->
     a. Verificar firma HMAC-SHA256 (si adapter la soporta)
     b. Parsear payload a lista de Message (via MessagingAdapter.parse_incoming)
     c. Dedup por meta_message_id (ventana 5min)
     d. Para cada mensaje: find_or_create_session_for_phone
     e. Invocar orchestrator con el mensaje como input
     f. Si eje3.whatsapp.send.enabled: enviar la respuesta via adapter.send()
     g. Siempre responder 200 OK a Meta (de otra manera reenvia)

Flag:
  - eje3.whatsapp.webhook.enabled -> habilita el endpoint POST (default: false)
  - eje3.whatsapp.send.enabled    -> habilita envio outbound (default: false)

En stub, adapter.send() solo loguea. Cambiar adapter en adapters.yaml para
produccion (MetaWhatsAppAdapter con credenciales reales).
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session as DBSession

from app.adapters.base import Message as AdapterMessage
from app.adapters.factory import get_messaging
from app.agents.orchestrator import Orchestrator
from app.config import get_settings
from app.config.features import is_enabled
from app.db import get_db
from app.messaging import dedup, find_or_create_session_for_phone
from app.models.db_models import Message, Session as SessionModel
from datetime import datetime

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])
log = logging.getLogger(__name__)


# ============================================================
# GET /webhook — verificacion inicial de Meta
# ============================================================
@router.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
):
    """Verificacion inicial — Meta envia GET con hub.mode=subscribe."""
    settings = get_settings()
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return int(hub_challenge) if hub_challenge.isdigit() else hub_challenge
    log.warning("Webhook verification failed: mode=%s", hub_mode)
    return {"status": "verification_failed"}


# ============================================================
# POST /webhook — recibir mensajes entrantes
# ============================================================
@router.post("/webhook")
async def receive_message(request: Request, db: DBSession = Depends(get_db)):
    """Procesa el webhook entrante de Meta.

    Siempre devuelve 200 (requerimiento de Meta para no reintentar).
    Los errores internos se loguean pero no se propagan al status HTTP.
    """
    # Si el flag esta OFF, devolver 200 pero ignorar (modo paused)
    if not is_enabled("eje3.whatsapp.webhook.enabled"):
        log.info("WhatsApp webhook recibido pero flag eje3.whatsapp.webhook.enabled=False; ignorado")
        return {"status": "ignored", "reason": "webhook_flag_off"}

    raw_body = await request.body()
    headers = {k.lower(): v for k, v in request.headers.items()}

    adapter = get_messaging()

    # 1. Verificar firma HMAC (si hay secreto configurado y header presente)
    #    Tolerante en dev: si no hay firma, continuamos. En produccion reforzar.
    sig_header = headers.get("x-hub-signature-256")
    if sig_header:
        if not adapter.verify_webhook_signature(raw_body, headers):
            log.warning("Firma HMAC invalida; rechazando webhook")
            raise HTTPException(status_code=401, detail="Invalid signature")

    # 2. Parsear payload a lista de Message
    try:
        incoming: list[AdapterMessage] = adapter.parse_incoming(raw_body, headers)
    except Exception as e:
        log.exception(f"Error parseando webhook: {e}")
        return {"status": "ignored", "reason": "parse_error"}

    if not incoming:
        return {"status": "ignored", "reason": "no_messages"}

    results = []
    for msg in incoming:
        meta_id = msg.metadata.get("meta_message_id")

        # 3. Dedup por meta_message_id
        if dedup.seen(meta_id):
            log.info(f"Mensaje {meta_id} ya procesado; dedup aplicado")
            results.append({"meta_id": meta_id, "status": "duplicate"})
            continue
        dedup.mark(meta_id)

        # 4. find_or_create_session_for_phone
        try:
            session_id = find_or_create_session_for_phone(db, msg.from_id)
        except Exception as e:
            log.exception(f"Error creando session para phone: {e}")
            results.append({"meta_id": meta_id, "status": "session_error"})
            continue

        # 5. Persistir mensaje entrante
        try:
            session = db.get(SessionModel, session_id)
            db.add(Message(session_id=session_id, role="user", content=msg.content))
            db.commit()
        except Exception as e:
            log.exception(f"Error persistiendo mensaje entrante: {e}")
            db.rollback()
            results.append({"meta_id": meta_id, "status": "persist_error"})
            continue

        # 6. Invocar orchestrator
        try:
            history_rows = (
                db.query(Message)
                .filter(Message.session_id == session_id)
                .order_by(Message.created_at.asc())
                .limit(20)
                .all()
            )
            history = [{"role": m.role, "content": m.content} for m in history_rows[:-1]]
            state = dict(session.state or {})

            orch = Orchestrator(db)
            result = orch.handle(
                user_message=msg.content,
                history=history,
                session_state=state,
                session_id=session_id,
                # Sin identity: WhatsApp usa phone, no JWT (en esta fase stub).
                # Si se integra con auth real (OTP via WhatsApp), aqui va la Identity.
            )
            reply_text = result.get("reply", "(sin respuesta)")

            # Persistir respuesta
            if "state_update" in result:
                state.update(result["state_update"])
            session.state = state
            session.current_phase = result.get("phase", session.current_phase)
            session.current_intent = result.get("intent", session.current_intent)
            db.add(Message(
                session_id=session_id,
                role="assistant",
                content=reply_text,
                agent=result.get("agent"),
                citations=result.get("citations"),
                confidence=result.get("confidence"),
            ))
            db.commit()
        except Exception as e:
            log.exception(f"Error en orchestrator para mensaje {meta_id}: {e}")
            db.rollback()
            results.append({"meta_id": meta_id, "status": "orchestrator_error"})
            continue

        # 7. Enviar respuesta outbound (si flag habilitado)
        sent = False
        if is_enabled("eje3.whatsapp.send.enabled"):
            try:
                out_msg = AdapterMessage(
                    channel="whatsapp",
                    direction="outbound",
                    from_id="upla-admision",
                    to_id=msg.from_id,
                    content=reply_text,
                    metadata={"in_reply_to": meta_id},
                    timestamp=datetime.utcnow(),
                )
                sent = adapter.send(out_msg)
            except Exception as e:
                log.exception(f"Error enviando reply outbound: {e}")

        results.append({
            "meta_id": meta_id,
            "status": "processed",
            "session_id": session_id,
            "agent": result.get("agent"),
            "reply_sent": sent,
            "reply_preview": reply_text[:100],
        })

    return {"status": "ok", "processed": len(results), "results": results}
