"""Endpoints de panel administrativo — protegidos por rol.

Separado del `admin.py` existente para dejar claro el alcance Eje 2:
estos endpoints exponen info agregada que requiere autorizacion.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query

from app.adapters.base import Identity, Role
from app.adapters.factory import get_datasource
from app.api.deps import require_role

router = APIRouter(prefix="/admin", tags=["admin"])
log = logging.getLogger(__name__)


@router.get("/overview")
def overview(identity: Identity = Depends(require_role(Role.STAFF, Role.ADMIN))):
    """Resumen agregado del proceso de admision. Requiere staff o admin."""
    ds = get_datasource()
    total = ds.count_inscripciones()
    por_modalidad = {}
    # Intentamos agrupar por modalidad si el adapter lo soporta
    try:
        modalidades = ["ordinario", "extraordinario", "cepre", "deportistas",
                       "primeros_puestos", "titulados_segunda_carrera"]
        for m in modalidades:
            por_modalidad[m] = ds.count_inscripciones({"modalidad": m})
    except Exception as e:
        log.warning(f"Agrupacion por modalidad no soportada por el adapter: {e}")

    return {
        "total_inscripciones": total,
        "por_modalidad": por_modalidad,
        "requested_by": identity.display_name,
        "role": identity.role.value,
        "source": ds.source_name,
    }


@router.get("/config")
def admin_config(identity: Identity = Depends(require_role(Role.ADMIN))):
    """Configuracion del sistema. Solo admin."""
    from app.config.features import load_features_config, load_adapters_config
    return {
        "features": load_features_config(),
        "adapters": load_adapters_config(),
        "requested_by": identity.display_name,
    }


@router.get("/inscripciones-rbac")
def list_inscripciones(
    limit: int = Query(default=50, le=200, ge=1),
    offset: int = Query(default=0, ge=0),
    modalidad: str | None = None,
    identity: Identity = Depends(require_role(Role.STAFF, Role.ADMIN)),
):
    """Lista paginada de inscripciones. Requiere staff o admin."""
    ds = get_datasource()
    filters = {}
    if modalidad:
        filters["modalidad"] = modalidad
    items = ds.list_inscripciones(filters=filters, limit=limit, offset=offset)
    total = ds.count_inscripciones(filters=filters)
    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
        "requested_by": identity.display_name,
    }
