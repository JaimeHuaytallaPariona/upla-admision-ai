"""Resumidor de conversaciones largas — Adenda 3 (v0.4).

Cuando el historial excede `max_direct_turns` (default 10), resume los
primeros N mensajes a un párrafo corto que se inyecta al prompt del RAG
agent como contexto. El summary se cachea en session.state para no
re-computar en cada turno.

Interfaz minimal: get_or_build_summary(history, state, llm) -> (summary, new_state)
"""
from __future__ import annotations

import hashlib
import logging
from typing import Optional

log = logging.getLogger(__name__)

MAX_DIRECT_TURNS = 10        # Si hay >= este nro de msgs, activamos summary
SUMMARIZE_UP_TO = 6          # Los primeros N msgs se resumen; el resto va directo
SUMMARY_MAX_TOKENS = 200

_SYSTEM_SUMMARY = (
    "Eres un resumidor de conversaciones. Resume la siguiente conversacion "
    "entre un postulante y el asistente de admision UPLA en 2-4 oraciones, "
    "preservando: (a) datos clave que mencionó el postulante (DNI, carrera, "
    "modalidad, fechas), (b) decisiones o acuerdos, (c) temas abiertos "
    "pendientes. NO inventes información que no esté en la conversación. "
    "Responde en un párrafo plano, sin viñetas, en 3a persona."
)


def _conversation_hash(messages: list[dict]) -> str:
    """Hash del contenido para detectar si ya fue resumido."""
    text = "\n".join(f"{m.get('role','?')}: {m.get('content','')}" for m in messages)
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def get_or_build_summary(
    history: list[dict],
    state: dict,
    llm,
) -> tuple[Optional[str], dict]:
    """Devuelve (summary, new_state). summary es None si no hace falta uno.

    Lógica:
      - Si len(history) < MAX_DIRECT_TURNS: no se resume (summary = None).
      - Si state ya tiene un summary y cubre la misma cabecera: reutilizar.
      - Si no, resumir los primeros SUMMARIZE_UP_TO msgs con el LLM y cachear.
    """
    new_state = dict(state)
    if len(history) < MAX_DIRECT_TURNS:
        return None, new_state

    head = history[:SUMMARIZE_UP_TO]
    head_hash = _conversation_hash(head)

    cached = state.get("conversation_summary") or {}
    if isinstance(cached, dict) and cached.get("hash") == head_hash:
        return cached.get("text"), new_state

    # Resumir — formatear la cabecera como prompt
    conv_text = "\n\n".join(
        f"{m.get('role','?').upper()}: {m.get('content','')}"
        for m in head
    )
    try:
        summary_text = llm.complete(
            system=_SYSTEM_SUMMARY,
            messages=[{"role": "user", "content": conv_text}],
            max_tokens=SUMMARY_MAX_TOKENS,
            temperature=0.0,
        )
    except Exception as e:
        log.warning(f"Summarizer falló: {e}")
        return None, new_state

    summary_text = (summary_text or "").strip()
    if not summary_text or len(summary_text) < 20:
        return None, new_state

    new_state["conversation_summary"] = {
        "hash": head_hash,
        "text": summary_text,
        "covers_turns": SUMMARIZE_UP_TO,
    }
    log.info(f"Summary generado ({len(summary_text)} chars, cubre {SUMMARIZE_UP_TO} turnos)")
    return summary_text, new_state


def inject_summary_into_messages(summary: Optional[str], messages: list[dict]) -> list[dict]:
    """Prepone el summary como mensaje 'system-like' al inicio de messages."""
    if not summary:
        return messages
    prefix = {
        "role": "user",
        "content": f"[RESUMEN DE CONVERSACION PREVIA]\n{summary}\n\n[FIN DEL RESUMEN]",
    }
    return [prefix] + messages
