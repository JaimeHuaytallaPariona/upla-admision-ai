"""Endpoints de panel administrativo — protegidos por rol.

Separado del `admin.py` existente para dejar claro el alcance Eje 2:
estos endpoints exponen info agregada que requiere autorizacion.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query

from fastapi import Request

from app.adapters.base import Identity, Role
from app.adapters.factory import get_datasource
from app.api.deps import require_role
from app.observability.audit import audit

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
def admin_config(
    request: Request,
    identity: Identity = Depends(require_role(Role.ADMIN)),
):
    """Configuracion del sistema. Solo admin. (Auditado)."""
    from app.config.features import load_features_config, load_adapters_config
    audit.event(
        action="admin.config.read",
        identity=identity,
        request=request,
        result="ok",
    )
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


@router.get("/analytics")
def analytics(identity: Identity = Depends(require_role(Role.STAFF, Role.ADMIN))):
    """Agregados para el panel de analytics. Requiere staff o admin.

    Devuelve:
      - funnel: cuántos postulantes en cada etapa (visita → inscripción → pago → resultado)
      - canales: distribución por canal
      - modalidades_top: top 5 modalidades más postuladas
    """
    from app.config.features import is_enabled
    if not is_enabled("eje7.admin.analytics.enabled"):
        return {"status": "disabled", "message": "Analytics deshabilitado (flag eje7.admin.analytics.enabled=false)"}

    ds = get_datasource()
    funnel = {
        "total_inscripciones": ds.count_inscripciones(),
    }

    # Distribución por canales (I-V)
    canales = {}
    for c in ["I", "II", "III", "IV", "V"]:
        try:
            canales[c] = ds.count_inscripciones({"canal": c})
        except Exception:
            canales[c] = 0

    # Top 5 modalidades
    modalidades_top = []
    for m in ["ordinario", "extraordinario", "cepre", "deportistas",
              "primeros_puestos", "titulados_segunda_carrera",
              "egresados_institutos", "mayores_30"]:
        try:
            n = ds.count_inscripciones({"modalidad": m})
            if n > 0:
                modalidades_top.append({"modalidad": m, "n": n})
        except Exception:
            pass
    modalidades_top.sort(key=lambda x: x["n"], reverse=True)

    return {
        "funnel": funnel,
        "canales": canales,
        "modalidades_top": modalidades_top[:5],
        "requested_by": identity.display_name,
        "source": ds.source_name,
    }
