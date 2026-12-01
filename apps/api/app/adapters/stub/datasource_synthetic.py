"""DataSource sintetico — carga los JSONL generados por apps/data-gen/.

Que simula:
  - Postulantes, inscripciones y resultados en memoria
  - Carga desde apps/data-gen/output/*.jsonl al inicio
  - Genera codigos de inscripcion incrementales con formato UPLA-YYYY-XXXXXX

Para pasar a produccion: reemplazar por UPLACRMAdapter que consulte la BD
real del CRM de admision.
"""
from __future__ import annotations

import json
import logging
import os
import random
import string
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from app.adapters.base import DataSourceAdapter

log = logging.getLogger(__name__)

# Prioridad: env var > ruta relativa al código (dev local) > fallback común
_DATA_DIR = Path(
    os.getenv("SYNTHETIC_DATA_DIR")
    or str(Path(__file__).resolve().parents[4] / "data-gen" / "output")
)
_LOCK = threading.Lock()


class SyntheticDataSource(DataSourceAdapter):
    def __init__(self, data_dir: Optional[str] = None):
        self._data_dir = Path(data_dir) if data_dir else _DATA_DIR
        self._postulantes: dict[str, dict[str, Any]] = {}
        self._inscripciones: list[dict[str, Any]] = []
        self._resultados: dict[str, dict[str, Any]] = {}
        self._seq = 0
        self._load()

    @property
    def source_name(self) -> str:
        return "synthetic"

    def _load(self) -> None:
        if not self._data_dir.exists():
            log.warning(
                "data-gen/output/ no existe (%s). "
                "Ejecuta `python apps/data-gen/generate_all.py` para popular.",
                self._data_dir,
            )
            return

        for path, target in [
            (self._data_dir / "postulantes.jsonl", "postulantes"),
            (self._data_dir / "inscripciones.jsonl", "inscripciones"),
            (self._data_dir / "resultados.jsonl", "resultados"),
        ]:
            if not path.exists():
                continue
            count = 0
            with path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    row = json.loads(line)
                    if target == "postulantes":
                        self._postulantes[row["dni"]] = row
                    elif target == "inscripciones":
                        self._inscripciones.append(row)
                    elif target == "resultados":
                        self._resultados[row["dni"]] = row
                    count += 1
            log.info("Cargados %d registros de %s", count, path.name)

        self._seq = len(self._inscripciones)

    def get_postulante_by_dni(self, dni: str) -> Optional[dict[str, Any]]:
        return self._postulantes.get(dni)

    def create_inscripcion(self, data: dict[str, Any]) -> str:
        with _LOCK:
            self._seq += 1
            # Formato UPLA-YYYY-XXXXXX donde XXXXXX es alfanumerico
            year = datetime.utcnow().year
            suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
            code = f"UPLA-{year}-{suffix}"
            data["codigo_inscripcion"] = code
            data["fecha_registro"] = datetime.utcnow().isoformat()
            self._inscripciones.append(data)
            log.info("Inscripcion sintetica creada: %s", code)
            return code

    def get_resultado(self, dni: str, proceso: Optional[str] = None) -> Optional[dict[str, Any]]:
        res = self._resultados.get(dni)
        if res and proceso and res.get("proceso") != proceso:
            return None
        return res

    def count_inscripciones(self, filters: Optional[dict[str, Any]] = None) -> int:
        if not filters:
            return len(self._inscripciones)
        return sum(1 for i in self._inscripciones if _matches(i, filters))

    def list_inscripciones(self, filters: Optional[dict[str, Any]] = None,
                            limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        matched = [i for i in self._inscripciones if not filters or _matches(i, filters)]
        return matched[offset:offset + limit]


def _matches(row: dict[str, Any], filters: dict[str, Any]) -> bool:
    return all(row.get(k) == v for k, v in filters.items())
