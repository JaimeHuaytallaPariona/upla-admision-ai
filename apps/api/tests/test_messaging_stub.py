"""Tests del StubWhatsAppAdapter — HMAC + parser Meta v18."""
import hashlib
import hmac
import json
import os

from app.adapters.stub.messaging_stub import StubWhatsAppAdapter, _STUB_SECRET
from app.adapters.base import Message


def _sign(body: bytes) -> str:
    return "sha256=" + hmac.new(_STUB_SECRET.encode(), body, hashlib.sha256).hexdigest()


def test_verify_webhook_signature_ok():
    adapter = StubWhatsAppAdapter()
    body = b'{"test":1}'
    headers = {"x-hub-signature-256": _sign(body)}
    assert adapter.verify_webhook_signature(body, headers) is True


def test_verify_webhook_signature_wrong_secret():
    adapter = StubWhatsAppAdapter()
    body = b'{"test":1}'
    headers = {"x-hub-signature-256": "sha256=0000"}
    assert adapter.verify_webhook_signature(body, headers) is False


def test_parse_incoming_valid_meta_payload():
    adapter = StubWhatsAppAdapter()
    payload = {
        "entry": [{
            "changes": [{
                "value": {
                    "metadata": {"display_phone_number": "51987654321"},
                    "messages": [{
                        "id": "wamid.abc123",
                        "from": "51999888777",
                        "timestamp": "1700000000",
                        "text": {"body": "Hola, quiero inscribirme"},
                    }]
                }
            }]
        }]
    }
    body = json.dumps(payload).encode()
    messages = adapter.parse_incoming(body, {})
    assert len(messages) == 1
    m = messages[0]
    assert m.channel == "whatsapp"
    assert m.direction == "inbound"
    assert m.from_id == "51999888777"
    assert m.content == "Hola, quiero inscribirme"
    assert m.metadata["meta_message_id"] == "wamid.abc123"


def test_send_outbound_returns_true():
    adapter = StubWhatsAppAdapter()
    msg = Message(
        channel="whatsapp",
        direction="outbound",
        from_id="upla",
        to_id="51999888777",
        content="Tu respuesta",
    )
    assert adapter.send(msg) is True
