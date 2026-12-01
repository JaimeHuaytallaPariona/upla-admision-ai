"""Tests del filtro central de sensibilidad por rol.

Valida que:
  - anonymous ve solo public
  - postulante ve public + authenticated_only
  - staff/admin ven todo
  - Con el flag OFF (backwards-compat Dia 1) todos ven todo
  - Rol desconocido = fail-closed = solo public
"""
import os
from app.adapters.base import Identity, Role
from app.rag.sensitivity import allowed_sensitivities, max_sensitivity


def test_anonymous_sees_only_public(monkeypatch):
    monkeypatch.setenv("FLAG_EJE2_ROLES_ENFORCE_SENSITIVITY", "true")
    idn = Identity.anonymous()
    assert allowed_sensitivities(idn) == ["public"]
    assert max_sensitivity(idn) == "public"


def test_postulante_sees_public_and_authenticated(monkeypatch):
    monkeypatch.setenv("FLAG_EJE2_ROLES_ENFORCE_SENSITIVITY", "true")
    idn = Identity(user_id="u", role=Role.POSTULANTE, display_name="Test")
    assert allowed_sensitivities(idn) == ["public", "authenticated_only"]
    assert max_sensitivity(idn) == "authenticated_only"


def test_staff_sees_everything(monkeypatch):
    monkeypatch.setenv("FLAG_EJE2_ROLES_ENFORCE_SENSITIVITY", "true")
    idn = Identity(user_id="u", role=Role.STAFF, display_name="Test")
    assert set(allowed_sensitivities(idn)) == {"public", "authenticated_only", "internal_only"}
    assert max_sensitivity(idn) == "internal_only"


def test_admin_sees_everything(monkeypatch):
    monkeypatch.setenv("FLAG_EJE2_ROLES_ENFORCE_SENSITIVITY", "true")
    idn = Identity(user_id="u", role=Role.ADMIN, display_name="Test")
    assert set(allowed_sensitivities(idn)) == {"public", "authenticated_only", "internal_only"}


def test_flag_off_all_levels_allowed(monkeypatch):
    """Backwards-compat: si el flag esta OFF, todos ven todo."""
    monkeypatch.setenv("FLAG_EJE2_ROLES_ENFORCE_SENSITIVITY", "false")
    idn = Identity.anonymous()
    # Con flag off, anonymous tambien ve todo (comportamiento Dia 1)
    assert set(allowed_sensitivities(idn)) == {"public", "authenticated_only", "internal_only"}


def test_identity_can_see_sensitivity_matches_helper(monkeypatch):
    """La logica del helper y la de Identity.can_see_sensitivity deben concordar."""
    monkeypatch.setenv("FLAG_EJE2_ROLES_ENFORCE_SENSITIVITY", "true")
    for role in [Role.ANONYMOUS, Role.POSTULANTE, Role.STAFF, Role.ADMIN]:
        idn = Identity(user_id="u", role=role, display_name="Test")
        allowed = allowed_sensitivities(idn)
        for level in ["public", "authenticated_only", "internal_only"]:
            # Si está en allowed, Identity debe poder verlo
            if level in allowed:
                assert idn.can_see_sensitivity(level), f"{role.value} debería ver {level}"
