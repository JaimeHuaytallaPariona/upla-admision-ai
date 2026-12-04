"""Mapeo phone -> session_id para WhatsApp.

Enfoque: guardamos el numero de telefono en `session.state["whatsapp_phone"]`.
Buscamos por ese campo con un JSON contains/equal en Postgres (JSONB).

Ventaja: sin migraciones de schema, aprovecha el JSONB state ya existente.
Limitacion: la consulta JSONB es O(n) en el peor caso; para scale real
agregar un indice GIN o una tabla auxiliar phone -> session_id.
"""
from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import text as sql_text
from sqlalchemy.orm import Session

from app.models.db_models import Session as SessionModel

log = logging.getLogger(__name__)


def find_session_by_phone(db: Session, phone: str) -> Optional[str]:
    """Devuelve el session_id asociado al phone, o None si no existe."""
    if not phone:
        return None
    try:
        row = db.execute(
            sql_text("""
                SELECT id FROM sessions
                WHERE (state::jsonb)->>'whatsapp_phone' = :phone
                  AND channel = 'whatsapp'
                ORDER BY updated_at DESC
                LIMIT 1
            """),
            {"phone": phone},
        ).fetchone()
        return row[0] if row else None
    except Exception as e:
        log.warning(f"Error buscando session por phone: {e}")
        return None


def find_or_create_session_for_phone(db: Session, phone: str) -> str:
    """Devuelve el session_id para el phone dado; crea una nueva si no existe."""
    if not phone:
        raise ValueError("phone vacio")

    sid = find_session_by_phone(db, phone)
    if sid:
        return sid

    # Crear nueva session con el phone en state
    session = SessionModel(
        channel="whatsapp",
        state={"whatsapp_phone": phone},
    )
    db.add(session)
    db.flush()
    sid = session.id
    db.commit()
    log.info(f"Creada nueva session WhatsApp para phone={phone[:4]}***: {sid}")
    return sid
