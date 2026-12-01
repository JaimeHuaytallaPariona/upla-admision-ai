"""Smoke test del Día 3 — Eje 3 WhatsApp webhook stub.

Flujo:
  1. GET verification OK/KO
  2. POST webhook sin firma -> 200 ignored si flag off, procesado si on
  3. POST webhook con firma invalida -> 401
  4. POST webhook con firma valida -> procesa + genera reply
  5. Re-envio del mismo mensaje -> dedup -> "duplicate"
  6. Dos phones distintos -> dos sessions distintas
"""
from __future__ import annotations

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import hashlib
import hmac
import json
import os

import httpx

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"

_passed = 0
_failed = 0


def ok(msg):
    global _passed
    _passed += 1
    print(f"{GREEN}\u2713{RESET} {msg}")


def fail(msg):
    global _failed
    _failed += 1
    print(f"{RED}\u2717{RESET} {msg}")


def check(name, fn):
    try:
        result = fn()
        ok(f"{name}: {result}" if result else name)
    except AssertionError as e:
        fail(f"{name}: {e}")
    except Exception as e:
        fail(f"{name}: {type(e).__name__}: {e}")


_SECRET = os.getenv("WHATSAPP_WEBHOOK_SECRET", "dev-only-webhook-secret")


def _sign(body: bytes) -> str:
    return "sha256=" + hmac.new(_SECRET.encode(), body, hashlib.sha256).hexdigest()


def _meta_payload(message_id="wamid.smoke001", phone="51999100100", text="Hola, info"):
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


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--api-url", default="http://localhost:8000")
    args = p.parse_args()

    base = args.api_url.rstrip("/") + "/api/v1"
    client = httpx.Client(timeout=60)

    print("=== SMOKE TEST DIA 3 — Eje 3 WhatsApp webhook stub ===\n")

    # 1. GET verification OK
    def _verify_ok():
        r = client.get(f"{base}/whatsapp/webhook", params={
            "hub.mode": "subscribe",
            "hub.challenge": "42",
            "hub.verify_token": "upla-admision-verify",
        })
        assert r.status_code == 200, f"status {r.status_code}"
        return f"challenge responded: {r.text[:20]}"
    check("GET webhook verification OK", _verify_ok)

    # 2. GET verification FAIL (wrong token)
    def _verify_fail():
        r = client.get(f"{base}/whatsapp/webhook", params={
            "hub.mode": "subscribe",
            "hub.challenge": "42",
            "hub.verify_token": "wrong-token",
        })
        assert r.status_code == 200
        assert "verification_failed" in r.text
        return "verification_failed responded"
    check("GET webhook con token incorrecto", _verify_fail)

    # 3. POST webhook con firma invalida -> 401
    def _bad_sig():
        payload = _meta_payload()
        body = json.dumps(payload).encode()
        r = client.post(
            f"{base}/whatsapp/webhook",
            content=body,
            headers={"Content-Type": "application/json", "x-hub-signature-256": "sha256=0000"},
        )
        assert r.status_code == 401, f"esperaba 401, got {r.status_code}"
        return f"status={r.status_code}"
    check("POST webhook con firma invalida", _bad_sig)

    # 4. POST webhook con firma valida -> procesa
    def _valid_post():
        payload = _meta_payload(message_id="wamid.smoke_valid", phone="51999100200")
        body = json.dumps(payload).encode()
        r = client.post(
            f"{base}/whatsapp/webhook",
            content=body,
            headers={"Content-Type": "application/json", "x-hub-signature-256": _sign(body)},
        )
        assert r.status_code == 200, f"status {r.status_code}: {r.text[:200]}"
        data = r.json()
        # Si flag off -> status=ignored. Si flag on -> status=ok con results
        if data.get("status") == "ignored":
            return "flag off -> ignored (esperado si flag no activo)"
        assert data["status"] == "ok"
        assert data["processed"] >= 1
        first = data["results"][0]
        return f"processed, agent={first.get('agent')}, reply_preview={first.get('reply_preview', '')[:40]}"
    check("POST webhook con firma valida", _valid_post)

    # 5. Dedup: enviar mismo mensaje 2 veces
    def _dedup():
        payload = _meta_payload(message_id="wamid.smoke_dedup", phone="51999100300")
        body = json.dumps(payload).encode()
        headers = {"Content-Type": "application/json", "x-hub-signature-256": _sign(body)}

        r1 = client.post(f"{base}/whatsapp/webhook", content=body, headers=headers)
        assert r1.status_code == 200
        d1 = r1.json()

        r2 = client.post(f"{base}/whatsapp/webhook", content=body, headers=headers)
        assert r2.status_code == 200
        d2 = r2.json()

        if d1.get("status") == "ignored":
            return "flag off -> dedup no aplicable"

        first_1 = d1["results"][0]
        first_2 = d2["results"][0]
        assert first_1["status"] == "processed"
        assert first_2["status"] == "duplicate", f"segunda llamada deberia ser duplicate, got {first_2}"
        return "primera=processed, segunda=duplicate"
    check("Dedup del mismo meta_message_id", _dedup)

    # 6. Dos phones distintos -> dos sessions
    def _two_phones():
        # Phone A
        bodyA = json.dumps(_meta_payload(message_id="wamid.smoke_A", phone="51999500001")).encode()
        rA = client.post(f"{base}/whatsapp/webhook", content=bodyA,
                        headers={"Content-Type": "application/json", "x-hub-signature-256": _sign(bodyA)})
        # Phone B
        bodyB = json.dumps(_meta_payload(message_id="wamid.smoke_B", phone="51999500002")).encode()
        rB = client.post(f"{base}/whatsapp/webhook", content=bodyB,
                        headers={"Content-Type": "application/json", "x-hub-signature-256": _sign(bodyB)})

        dA = rA.json()
        dB = rB.json()
        if dA.get("status") == "ignored":
            return "flag off -> no aplicable"

        sidA = dA["results"][0].get("session_id")
        sidB = dB["results"][0].get("session_id")
        assert sidA and sidB
        assert sidA != sidB, f"ambos phones comparten session: {sidA}"
        return f"sidA={sidA[:8]}..., sidB={sidB[:8]}..., distintas={sidA != sidB}"
    check("Dos phones crean sessions distintas", _two_phones)

    print(f"\n=== Resultado: {_passed} OK, {_failed} fallidos ===")
    sys.exit(0 if _failed == 0 else 1)


if __name__ == "__main__":
    main()
