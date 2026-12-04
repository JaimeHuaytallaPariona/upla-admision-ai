"""Paquete messaging — dedup de webhooks + mapeo phone -> session."""
from app.messaging.dedup import WebhookDeduplicator, dedup
from app.messaging.session_map import find_or_create_session_for_phone

__all__ = [
    "WebhookDeduplicator",
    "dedup",
    "find_or_create_session_for_phone",
]
