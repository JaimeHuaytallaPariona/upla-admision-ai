"""Endpoint principal de chat. Entry-point del orquestador multiagente."""
import logging

import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.adapters.base import Identity
from app.agents.intent_router import classify, intent_to_agent
from app.agents.orchestrator import INTENT_TO_PHASE, Orchestrator
from app.agents.rag_agent import RAGAgent
from app.api.deps import get_current_identity
from app.rag.sensitivity import max_sensitivity
from app.db import get_db
from app.models.db_models import Message, Session as SessionModel
from app.models.schemas import ChatRequest, ChatResponse, Citation

router = APIRouter(prefix="/chat", tags=["chat"])
log = logging.getLogger(__name__)


@router.post("", response_model=ChatResponse)
def post_message(req: ChatRequest, request: Request, db: Session = Depends(get_db)):
    try:
        db.rollback()
    except Exception:
        pass

    # --- Fase 1: persistir sesion y mensaje del usuario ---
    if req.session_id:
        session = db.get(SessionModel, req.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Sesion no encontrada")
    else:
        session = SessionModel(channel=req.channel)
        db.add(session)
        db.flush()

    if req.dni:
        session.dni = req.dni
        session.identity_level = "authenticated"

    user_msg = Message(session_id=session.id, role="user", content=req.message)
    db.add(user_msg)
    db.commit()  # Persiste sesion + mensaje del usuario

    session_id = session.id
    session = db.get(SessionModel, session_id)  # re-fetch

    recent = (
        db.query(Message)
        .filter(Message.session_id == session.id)
        .order_by(Message.created_at.asc())
        .limit(20)
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in recent[:-1]]

    # --- Fase 2: orquestar y procesar ---
    state = dict(session.state or {})
    # Identity del middleware (tiene precedencia sobre identity_level legacy)
    identity: Identity = get_current_identity(request)

    orch = Orchestrator(db)
    try:
        result = orch.handle(
            user_message=req.message,
            history=history,
            session_state=state,
            session_id=session.id,
            identity=identity,
            identity_level=session.identity_level,
        )
    except Exception:
        log.exception("Fallo del orquestador")
        try:
            db.rollback()
        except Exception:
            pass
        session = db.get(SessionModel, session_id) or session
        result = {
            "reply": "Lo siento, tengo un problema tecnico. Puedes intentar nuevamente o contactar al 964 123 456.",
            "citations": [],
            "agent": "error",
            "confidence": 0.0,
            "requires_handoff": True,
            "phase": session.current_phase if session else "atencion",
            "intent": None,
        }

    if "state_update" in result:
        state.update(result["state_update"])

    # --- Fase 3: persistir respuesta del asistente ---
    try:
        session.state = state
        session.current_phase = result.get("phase", session.current_phase)
        session.current_intent = result.get("intent", session.current_intent)
        assistant_msg = Message(
            session_id=session.id,
            role="assistant",
            content=result["reply"],
            agent=result.get("agent"),
            citations=result.get("citations"),
            confidence=result.get("confidence"),
        )
        db.add(assistant_msg)
        db.commit()
    except Exception:
        log.exception("Fallo al persistir respuesta del asistente")
        try:
            db.rollback()
        except Exception:
            pass

    return ChatResponse(
        session_id=session.id,
        reply=result["reply"],
        citations=[Citation(**c) if not isinstance(c, Citation) else c for c in result.get("citations", [])],
        agent=result.get("agent", "unknown"),
        phase=session.current_phase,
        intent=session.current_intent,
        confidence=result.get("confidence", 0.0),
        requires_handoff=result.get("requires_handoff", False),
        quick_replies=result.get("quick_replies", []),
    )



# ============================================================
# Streaming endpoint — Adenda 2 (v0.4)
# ============================================================
def _sse(event: str, data) -> str:
    """Formatea un evento SSE."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/stream")
def post_message_stream(
    req: ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Endpoint streaming SSE. Solo aplica streaming si el intent dispara RAGAgent.

    Para otros agentes (greeting, inscription, etc.), devuelve la respuesta
    completa en un solo evento 'done' — porque esos agentes son instantáneos
    y no justifican streaming.

    Formato SSE:
      event: start   { session_id, agent, intent, confidence, phase }
      event: chunk   { text }          # solo cuando agent = "rag"
      event: done    { reply, citations, quick_replies, requires_handoff, ... }
    """
    try:
        db.rollback()
    except Exception:
        pass

    # --- Fase 1: setup de sesión + persistir mensaje del usuario ---
    if req.session_id:
        session = db.get(SessionModel, req.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Sesion no encontrada")
    else:
        session = SessionModel(channel=req.channel)
        db.add(session)
        db.flush()

    if req.dni:
        session.dni = req.dni
        session.identity_level = "authenticated"

    user_msg = Message(session_id=session.id, role="user", content=req.message)
    db.add(user_msg)
    db.commit()

    session_id = session.id
    session = db.get(SessionModel, session_id)

    recent = (
        db.query(Message)
        .filter(Message.session_id == session.id)
        .order_by(Message.created_at.asc())
        .limit(20)
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in recent[:-1]]

    identity: Identity = get_current_identity(request)

    # --- Fase 2: decidir si usar streaming (solo agente RAG) ---
    state = dict(session.state or {})

    # Si hay flujo de inscripción en curso o awaiting DNI, NO streameamos —
    # usamos el flujo tradicional con orchestrator.handle()
    in_special_flow = (
        state.get("inscripcion_step") is not None
        or state.get("awaiting") == "dni"
    )

    def event_generator():
        # Heartbeat inmediato: fuerza a proxies (cloudflared, etc.) a vaciar
        # su buffer y mandar el primer byte al cliente al toque. Sin esto, con
        # agentes non-RAG (que no hacen streaming real) el cliente no ve nada
        # hasta que el LLM termina (10-60s con Ollama local), y el timeout
        # del primer chunk en el frontend dispara el fallback innecesariamente.
        yield ": heartbeat\n\n"

        if in_special_flow:
            # Flujo especial: respuesta completa en un solo evento
            orch = Orchestrator(db)
            try:
                result = orch.handle(
                    user_message=req.message,
                    history=history,
                    session_state=state,
                    session_id=session.id,
                    identity=identity,
                    identity_level=session.identity_level,
                )
            except Exception:
                log.exception("Fallo orchestrator en /stream (special flow)")
                result = {
                    "reply": "Lo siento, tengo un problema técnico. Intenta otra vez.",
                    "agent": "error",
                    "intent": None,
                    "phase": session.current_phase,
                    "citations": [],
                    "confidence": 0.0,
                    "requires_handoff": True,
                }
            yield _sse("start", {
                "session_id": session_id,
                "agent": result.get("agent"),
                "intent": result.get("intent"),
                "confidence": result.get("confidence", 0.0),
                "phase": result.get("phase"),
            })
            yield _sse("chunk", {"text": result.get("reply", "")})
            _persist_assistant_reply(db, session_id, result)
            yield _sse("done", _result_payload(session_id, result))
            return

        # Clasificar intent para decidir agente
        intent, confidence, mechanism = classify(req.message)
        agent_name = intent_to_agent(intent)
        phase = INTENT_TO_PHASE.get(intent, "atencion")

        if agent_name == "rag":
            # STREAMING REAL
            yield _sse("start", {
                "session_id": session_id,
                "agent": "rag",
                "intent": intent,
                "confidence": confidence,
                "phase": phase,
                "mechanism": mechanism,
            })
            rag = RAGAgent(db)
            sens = max_sensitivity(identity)
            final_result = {}
            try:
                full_reply = ""
                for event in rag.run_stream(req.message, history, sensitivity_max=sens, session_state=state):
                    if event["type"] == "chunk":
                        full_reply += event["text"]
                        yield _sse("chunk", {"text": event["text"]})
                    elif event["type"] == "done":
                        final_result = event
                        final_result.setdefault("intent", intent)
                        final_result.setdefault("phase", phase)
                        break
                if not final_result:
                    final_result = {
                        "reply": full_reply,
                        "citations": [],
                        "agent": "rag",
                        "intent": intent,
                        "phase": phase,
                        "confidence": confidence,
                        "requires_handoff": False,
                    }
            except Exception:
                log.exception("Fallo en run_stream del RAG")
                final_result = {
                    "reply": "Lo siento, tengo un problema técnico.",
                    "agent": "error",
                    "intent": intent,
                    "phase": phase,
                    "citations": [],
                    "confidence": 0.0,
                    "requires_handoff": True,
                }
            _persist_assistant_reply(db, session_id, final_result)
            yield _sse("done", _result_payload(session_id, final_result))
            return

        # Otros agentes: ejecutar normal y empaquetar en un evento
        orch = Orchestrator(db)
        try:
            result = orch.handle(
                user_message=req.message,
                history=history,
                session_state=state,
                session_id=session.id,
                identity=identity,
                identity_level=session.identity_level,
            )
        except Exception:
            log.exception("Fallo orchestrator en /stream (non-rag)")
            result = {
                "reply": "Lo siento, tengo un problema técnico.",
                "agent": "error",
                "intent": intent,
                "phase": phase,
                "citations": [],
                "confidence": 0.0,
                "requires_handoff": True,
            }
        yield _sse("start", {
            "session_id": session_id,
            "agent": result.get("agent", agent_name),
            "intent": result.get("intent", intent),
            "confidence": result.get("confidence", confidence),
            "phase": result.get("phase", phase),
        })
        yield _sse("chunk", {"text": result.get("reply", "")})
        _persist_assistant_reply(db, session_id, result)
        yield _sse("done", _result_payload(session_id, result))

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # desactivar buffer de nginx si lo hay
        },
    )


def _persist_assistant_reply(db: Session, session_id: str, result: dict) -> None:
    """Guarda en DB el mensaje del asistente + actualiza estado de sesión."""
    try:
        session = db.get(SessionModel, session_id)
        if not session:
            return
        state = dict(session.state or {})
        if "state_update" in result:
            state.update(result["state_update"])
        session.state = state
        session.current_phase = result.get("phase", session.current_phase)
        session.current_intent = result.get("intent", session.current_intent)
        db.add(Message(
            session_id=session_id,
            role="assistant",
            content=result.get("reply", ""),
            agent=result.get("agent"),
            citations=result.get("citations"),
            confidence=result.get("confidence"),
        ))
        db.commit()
    except Exception:
        log.exception("Fallo al persistir respuesta streaming")
        try:
            db.rollback()
        except Exception:
            pass


def _result_payload(session_id: str, result: dict) -> dict:
    """Construye el payload del evento 'done' — mismo shape que ChatResponse."""
    return {
        "session_id": session_id,
        "reply": result.get("reply", ""),
        "citations": result.get("citations", []),
        "agent": result.get("agent", "unknown"),
        "phase": result.get("phase", "atencion"),
        "intent": result.get("intent"),
        "confidence": result.get("confidence", 0.0),
        "requires_handoff": result.get("requires_handoff", False),
        "quick_replies": result.get("quick_replies", []),
    }
