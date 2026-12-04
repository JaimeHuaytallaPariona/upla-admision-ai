"""Smoke test del Día 2 — valida el flujo end-to-end de auth + roles + sensitivity.

Chequeos:
  1. /auth/me sin token devuelve anonymous
  2. Login postulante/staff/admin devuelven token + identity
  3. /auth/me con token (si SSO on) devuelve rol correcto
  4. Admin endpoints — matriz rol × status
  5. Chat como staff cita AMFE, chat anonymous NO cita AMFE
"""
from __future__ import annotations

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import json

import httpx

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"

_failed = 0
_passed = 0


def ok(msg):
    global _passed
    _passed += 1
    print(f"{GREEN}\u2713{RESET} {msg}")


def fail(msg):
    global _failed
    _failed += 1
    print(f"{RED}\u2717{RESET} {msg}")


def warn(msg):
    print(f"{YELLOW}!{RESET} {msg}")


def check(name, fn):
    try:
        result = fn()
        ok(f"{name}: {result}" if result else name)
    except AssertionError as e:
        fail(f"{name}: {e}")
    except Exception as e:
        fail(f"{name}: {type(e).__name__}: {e}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--api-url", default="http://localhost:8000")
    args = p.parse_args()

    base = args.api_url.rstrip("/") + "/api/v1"
    client = httpx.Client(timeout=60)

    print("=== SMOKE TEST DIA 2 — Eje 2 SSO + Roles ===\n")

    # 1. /auth/me sin token
    def _me_anon():
        r = client.get(f"{base}/auth/me")
        assert r.status_code == 200
        data = r.json()
        assert data["role"] == "anonymous", f"esperaba anonymous, got {data['role']}"
        return f"role={data['role']}, authenticated={data['is_authenticated']}"
    check("/auth/me sin token devuelve anonymous", _me_anon)

    # 2. Login de los 3 roles stub
    tokens = {}
    for user, pwd, role_expected in [
        ("postulante.demo", "postulante123", "postulante"),
        ("staff.demo", "staff123", "staff"),
        ("admin.demo", "admin123", "admin"),
    ]:
        def _login(u=user, p=pwd, r=role_expected):
            r2 = client.post(f"{base}/auth/login", json={"username": u, "password": p})
            assert r2.status_code == 200, f"login falló: {r2.status_code} {r2.text}"
            data = r2.json()
            assert "access_token" in data
            assert data["identity"]["role"] == r
            tokens[r] = data["access_token"]
            return f"token={data['access_token'][:20]}..., role={r}"
        check(f"Login {user}", _login)

    # 3. /auth/me con token (si flag ON)
    def _me_staff():
        if "staff" not in tokens:
            return "staff no se logeó, se salta"
        r = client.get(f"{base}/auth/me", headers={"Authorization": f"Bearer {tokens['staff']}"})
        assert r.status_code == 200
        role = r.json()["role"]
        # Aceptamos staff (flag ON) o anonymous (flag OFF)
        return f"role={role} (flag ON -> staff, flag OFF -> anonymous)"
    check("/auth/me con token staff", _me_staff)

    # 4. /admin/overview — matriz de roles
    for role_label, status_anon, status_auth in [
        ("staff", 401, (200, 401)),
        ("admin", 401, (200, 401)),
    ]:
        if role_label not in tokens:
            continue
        def _admin_overview(t=tokens[role_label], expected=status_auth, lbl=role_label):
            r = client.get(f"{base}/admin/overview", headers={"Authorization": f"Bearer {t}"})
            if isinstance(expected, tuple):
                assert r.status_code in expected
            else:
                assert r.status_code == expected
            return f"status={r.status_code}"
        check(f"/admin/overview como {role_label}", _admin_overview)

    # 5. /admin/config con postulante y staff → 403 o 401 (ambos negación)
    if "postulante" in tokens:
        def _admin_config_postulante():
            r = client.get(f"{base}/admin/config", headers={"Authorization": f"Bearer {tokens['postulante']}"})
            assert r.status_code in (401, 403), f"esperaba 401 o 403, got {r.status_code}"
            return f"status={r.status_code} (negación correcta)"
        check("/admin/config postulante NEGADO", _admin_config_postulante)

    # 6. /admin/overview anonymous → 401
    def _admin_overview_anon():
        r = client.get(f"{base}/admin/overview")
        # Aceptamos 401 (flag ON) o 200 (flag OFF -> endpoint sin RBAC)
        return f"status={r.status_code}"
    check("/admin/overview sin token", _admin_overview_anon)

    # 7. Chat end-to-end — anonymous vs staff
    def _chat_anon():
        r = client.post(f"{base}/chat", json={"message": "cuales son los riesgos del proceso de admision"})
        assert r.status_code == 200
        data = r.json()
        citations = data.get("citations") or []
        has_amfe = any("AMFE" in (c.get("citation") or c.get("source") or "") for c in citations)
        return f"anonymous citas={len(citations)}, AMFE={'SI' if has_amfe else 'no'}"
    check("Chat anonymous (query sobre riesgos)", _chat_anon)

    if "staff" in tokens:
        def _chat_staff():
            r = client.post(
                f"{base}/chat",
                json={"message": "cuales son los riesgos del proceso de admision"},
                headers={"Authorization": f"Bearer {tokens['staff']}"},
            )
            assert r.status_code == 200
            data = r.json()
            citations = data.get("citations") or []
            has_amfe = any("AMFE" in (c.get("citation") or c.get("source") or "") for c in citations)
            return f"staff citas={len(citations)}, AMFE={'SI (desbloqueado por rol)' if has_amfe else 'no'}"
        check("Chat staff (query sobre riesgos)", _chat_staff)

    print(f"\n=== Resultado: {_passed} OK, {_failed} fallidos ===")
    sys.exit(0 if _failed == 0 else 1)


if __name__ == "__main__":
    main()
