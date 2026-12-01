"""Tests del endpoint POST /webhooks/whatsapp — flow completo."""
import hashlib
import hmac
import json
import pytest
from fastapi.testclient import TestClient

from app.adapters.stub.messaging_stub import _STUB_SECRET
from app.main import app
from app.messaging.dedup import dedup

client = TestClient(app)


def _sign(body: bytes) -> str:
    return "sha256=" + hmac.new(_STUB_SECRET.encode(), body, hashlib.sha256).hexdigest()


def _meta_payload(message_id="wamid.test001", phone="51999111222", text="Hola"):
    return {
        "entry": [{
            "changes": [{
                "value": {
                    "metadata": {"display_phone_number": "51987654321"},
                    "messages": [{
                        "id": message_id,
                        "from": phone,
                        "timestamp": "1700000000",
                        "text": {"body": text},
                    }]
                }
            }]
        }]
    }


@pytest.fixture(autouse=True)
def _clear_dedup():
    dedup.clear()
    yield
    dedup.clear()


def test_webhook_flag_off_returns_ignored(monkeypatch):
    """Si el flag esta OFF, responde 200 pero no procesa."""
    monkeypatch.setenv("FLAG_EJE3_WHATSAPP_WEBHOOK_ENABLED", "false")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None

    body = json.dumps(_meta_payload()).encode()
    r = client.post(
        "/api/v1/whatsapp/webhook",
        content=body,
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ignored"
    assert "webhook_flag_off" in data.get("reason", "")


def test_webhook_flag_on_processes_message(monkeypatch):
    """Con flag ON, el webhook procesa el mensaje end-to-end."""
    monkeypatch.setenv("FLAG_EJE3_WHATSAPP_WEBHOOK_ENABLED", "true")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None

    payload = _meta_payload(message_id="wamid.process001", phone="51999333444", text="Hola")
    body = json.dumps(payload).encode()
    r = client.post(
        "/api/v1/whatsapp/webhook",
        content=body,
        headers={"Content-Type": "application/json", "x-hub-signature-256": _sign(body)},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["processed"] >= 1
    # El primer resultado debe ser 'processed'
    first = data["results"][0]
    assert first["status"] in ("processed",)
    assert first["meta_id"] == "wamid.process001"


def test_webhook_dedup_same_message(monkeypatch):
    """Enviar el mismo mensaje dos veces: segunda vez debe ser duplicate."""
    monkeypatch.setenv("FLAG_EJE3_WHATSAPP_WEBHOOK_ENABLED", "true")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None

    payload = _meta_payload(message_id="wamid.dup001", phone="51999555666")
    body = json.dumps(payload).encode()
    headers = {"Content-Type": "application/json", "x-hub-signature-256": _sign(body)}

    r1 = client.post("/api/v1/whatsapp/webhook", content=body, headers=headers)
    assert r1.status_code == 200
    assert r1.json()["results"][0]["status"] == "processed"

    r2 = client.post("/api/v1/whatsapp/webhook", content=body, headers=headers)
    assert r2.status_code == 200
    assert r2.json()["results"][0]["status"] == "duplicate"


def test_webhook_invalid_signature_rejected(monkeypatch):
    """Firma invalida devuelve 401."""
    monkeypatch.setenv("FLAG_EJE3_WHATSAPP_WEBHOOK_ENABLED", "true")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None

    body = json.dumps(_meta_payload()).encode()
    r = client.post(
        "/api/v1/whatsapp/webhook",
        content=body,
        headers={"Content-Type": "application/json", "x-hub-signature-256": "sha256=invalid"},
    )
    assert r.status_code == 401


def test_webhook_empty_payload_ignored(monkeypatch):
    """Payload vacio sin messages -> ignored sin error."""
    monkeypatch.setenv("FLAG_EJE3_WHATSAPP_WEBHOOK_ENABLED", "true")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None

    body = json.dumps({"entry": []}).encode()
    r = client.post(
        "/api/v1/whatsapp/webhook",
        content=body,
        headers={"Content-Type": "application/json", "x-hub-signature-256": _sign(body)},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "ignored"


def test_webhook_get_verification_ok():
    """GET con token correcto devuelve el challenge."""
    r = client.get(
        "/api/v1/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.challenge": "12345",
            "hub.verify_token": "upla-admision-verify",
        },
    )
    assert r.status_code == 200
    assert r.text.strip('"') == "12345"


def test_webhook_get_verification_bad_token():
    """GET con token incorrecto devuelve verification_failed."""
    r = client.get(
        "/api/v1/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.challenge": "999",
            "hub.verify_token": "wrong",
        },
    )
    assert r.status_code == 200
    assert "verification_failed" in r.text
