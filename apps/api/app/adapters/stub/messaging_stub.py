"""Stub de MessagingAdapter (WhatsApp) — loguea los envios sin llamar a Meta.

Que simula:
  - Envio OK siempre (log INFO)
  - Verificacion de firma de webhook: valida contra token compartido simple
  - Parser de webhook: acepta formato Meta Business API v18+

Para pasar a produccion: reemplazar por MetaWhatsAppAdapter que llame al
Graph API real con credenciales de Meta Business.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
from datetime import datetime
from typing import Literal

from app.adapters.base import Message, MessagingAdapter

log = logging.getLogger(__name__)

_STUB_SECRET = os.getenv("WHATSAPP_WEBHOOK_SECRET", "dev-only-webhook-secret")


class StubWhatsAppAdapter(MessagingAdapter):
    @property
    def channel(self) -> Literal["whatsapp"]:
        return "whatsapp"

    def send(self, message: Message) -> bool:
        if message.channel != "whatsapp":
            log.error("StubWhatsAppAdapter recibio mensaje de canal %s", message.channel)
            return False
        log.info(
            "[STUB WhatsApp] -> %s: %s%s",
            message.to_id,
            message.content[:80],
            " ..." if len(message.content) > 80 else "",
        )
        return True

    def verify_webhook_signature(self, body: bytes, headers: dict[str, str]) -> bool:
        """Verifica firma HMAC-SHA256 con secreto compartido (formato Meta)."""
        signature = headers.get("x-hub-signature-256", "").removeprefix("sha256=")
        if not signature:
            return False
        expected = hmac.new(_STUB_SECRET.encode(), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(signature, expected)

    def parse_incoming(self, body: bytes, headers: dict[str, str]) -> list[Message]:
        """Parser compatible con formato Meta Graph API v18+."""
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            log.warning("Webhook body no es JSON valido")
            return []

        messages: list[Message] = []
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for msg in value.get("messages", []):
                    text = msg.get("text", {}).get("body", "")
                    media = []
                    if msg.get("image"):
                        media.append(f"image:{msg['image'].get('id', '')}")
                    if msg.get("document"):
                        media.append(f"doc:{msg['document'].get('id', '')}")

                    ts = msg.get("timestamp")
                    try:
                        timestamp = datetime.fromtimestamp(int(ts)) if ts else datetime.utcnow()
                    except (ValueError, TypeError):
                        timestamp = datetime.utcnow()

                    messages.append(Message(
                        channel="whatsapp",
                        direction="inbound",
                        from_id=msg.get("from", "unknown"),
                        to_id=value.get("metadata", {}).get("display_phone_number", "upla"),
                        content=text,
                        media_urls=media,
                        metadata={"meta_message_id": msg.get("id")},
                        timestamp=timestamp,
                    ))
        return messages
