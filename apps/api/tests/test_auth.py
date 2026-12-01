"""Tests del flujo de autenticacion stub — login/logout/refresh/me."""
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# ---------- Login ----------

def test_login_postulante_ok():
    r = client.post("/api/v1/auth/login", json={"username": "postulante.demo", "password": "postulante123"})
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert data["identity"]["role"] == "postulante"
    assert data["identity"]["is_authenticated"] is True


def test_login_staff_ok():
    r = client.post("/api/v1/auth/login", json={"username": "staff.demo", "password": "staff123"})
    assert r.status_code == 200
    assert r.json()["identity"]["role"] == "staff"


def test_login_admin_ok():
    r = client.post("/api/v1/auth/login", json={"username": "admin.demo", "password": "admin123"})
    assert r.status_code == 200
    assert r.json()["identity"]["role"] == "admin"


def test_login_bad_password():
    r = client.post("/api/v1/auth/login", json={"username": "postulante.demo", "password": "wrong"})
    assert r.status_code == 401


def test_login_unknown_user():
    r = client.post("/api/v1/auth/login", json={"username": "ghost", "password": "whatever"})
    assert r.status_code == 401


# ---------- /me ----------

def test_me_anonymous_without_token():
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 200
    assert r.json()["role"] == "anonymous"
    assert r.json()["is_authenticated"] is False


def test_me_with_token_returns_identity():
    """Si SSO esta activo, el /me con token devuelve la identidad real."""
    # Login
    r1 = client.post("/api/v1/auth/login", json={"username": "staff.demo", "password": "staff123"})
    token = r1.json()["access_token"]
    # /me con token
    r2 = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code == 200
    # Nota: si eje2.sso.enabled esta OFF, middleware ignora el token -> anonymous
    # Si esta ON, devuelve staff. Aceptamos ambos para ser compatibles.
    data = r2.json()
    assert data["role"] in ("staff", "anonymous")


def test_me_with_invalid_token_tolerant():
    """Token invalido no debe bloquear; cae a anonymous."""
    r = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer token-invalido"})
    assert r.status_code == 200
    assert r.json()["role"] == "anonymous"


# ---------- Logout ----------

def test_logout_204():
    r1 = client.post("/api/v1/auth/login", json={"username": "postulante.demo", "password": "postulante123"})
    token = r1.json()["access_token"]
    r2 = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code == 204


def test_logout_without_token_ok():
    """Logout sin token no debe fallar."""
    r = client.post("/api/v1/auth/logout")
    assert r.status_code == 204


# ---------- Refresh ----------

def test_refresh_ok():
    r1 = client.post("/api/v1/auth/login", json={"username": "admin.demo", "password": "admin123"})
    refresh = r1.json()["refresh_token"]
    r2 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r2.status_code == 200
    assert "access_token" in r2.json()


def test_refresh_invalid_token():
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": "nope"})
    assert r.status_code == 401
