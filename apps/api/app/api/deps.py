"""Dependencies FastAPI reutilizables para autorizacion.

Uso tipico:

    from app.api.deps import get_current_identity, require_role
    from app.adapters.base import Role

    @router.get("/me")
    def me(identity: Identity = Depends(get_current_identity)):
        return {"user": identity.display_name}

    @router.get("/admin/stats")
    def stats(identity: Identity = Depends(require_role(Role.STAFF, Role.ADMIN))):
        ...
"""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status

from app.adapters.base import Identity, Role


def get_current_identity(request: Request) -> Identity:
    """Devuelve la identidad inyectada por AuthMiddleware. Nunca None."""
    identity = getattr(request.state, "identity", None)
    if identity is None:
        # AuthMiddleware no corrio (test sin middleware, etc) -> anonymous
        identity = Identity.anonymous()
    return identity


def require_authenticated(
    identity: Identity = Depends(get_current_identity),
) -> Identity:
    """Exige que el request este autenticado (cualquier rol != anonymous)."""
    if not identity.is_authenticated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticacion requerida",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return identity


def require_role(*allowed: Role):
    """Factory de dependency. Exige que el identity tenga uno de los roles dados.

    Devuelve 401 si no autenticado, 403 si autenticado pero rol insuficiente.
    """
    allowed_set = set(allowed)

    def _dep(identity: Identity = Depends(get_current_identity)) -> Identity:
        if not identity.is_authenticated:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Autenticacion requerida",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if identity.role not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Rol insuficiente. Requiere uno de: {[r.value for r in allowed]}",
            )
        return identity

    return _dep
