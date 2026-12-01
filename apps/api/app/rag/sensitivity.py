"""Modulo centralizado — mapea Identity -> lista de sensitivities permitidas.

Es la unica fuente de verdad para decidir que chunks puede ver cada rol.
Fail-closed: cualquier rol desconocido ve solo chunks `public`.

Uso:
    from app.rag.sensitivity import allowed_sensitivities
    allowed = allowed_sensitivities(identity)
    # -> ["public"] | ["public", "authenticated_only"] | ["public", "authenticated_only", "internal_only"]
"""
from __future__ import annotations

from app.adapters.base import Identity, Role
from app.config.features import is_enabled

_ALL = ["public", "authenticated_only", "internal_only"]


def allowed_sensitivities(identity: Identity) -> list[str]:
    """Niveles de sensibilidad que la identidad puede ver.

    Si el flag `eje2.roles.enforce_sensitivity` esta OFF (backwards-compat Dia 1),
    devuelve todos los niveles (comportamiento previo al Eje 2).
    """
    if not is_enabled("eje2.roles.enforce_sensitivity"):
        return list(_ALL)

    if identity.role == Role.ANONYMOUS:
        return ["public"]
    if identity.role == Role.POSTULANTE:
        return ["public", "authenticated_only"]
    if identity.role in (Role.STAFF, Role.ADMIN):
        return list(_ALL)
    # Fail-closed: rol desconocido ve solo publico
    return ["public"]


def max_sensitivity(identity: Identity) -> str:
    """Devuelve el nivel maximo (compatible con retriever.sensitivity_max)."""
    allowed = allowed_sensitivities(identity)
    if "internal_only" in allowed:
        return "internal_only"
    if "authenticated_only" in allowed:
        return "authenticated_only"
    return "public"
