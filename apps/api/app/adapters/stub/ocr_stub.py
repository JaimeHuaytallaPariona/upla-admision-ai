"""Stub de OCRAdapter — devuelve datos sinteticos con alta confidence.

Que simula:
  - OCR exitoso de un DNI peruano estandar
  - Si la imagen incluye un filename con 'blurry' o 'dark', baja la confidence
  - Si incluye 'invalid', devuelve warnings

Para pasar a produccion: reemplazar por AWS Textract, Azure Document
Intelligence o Google Cloud Vision.
"""
from __future__ import annotations

import hashlib
import logging
from typing import Optional

from app.adapters.base import OCRAdapter, OCRResult

log = logging.getLogger(__name__)

# Perfiles sinteticos pre-cargados por hash de imagen (para demos reproducibles)
_SYNTHETIC_PROFILES = [
    {
        "nombres": "ANA MARIA",
        "apellido_paterno": "PEREZ",
        "apellido_materno": "QUISPE",
        "dni": "99000001",
        "fecha_nacimiento": "15/03/2007",
        "sexo": "FEMENINO",
        "ubigeo": "150101",
        "departamento": "JUNIN",
        "provincia": "HUANCAYO",
    },
    {
        "nombres": "CARLOS ENRIQUE",
        "apellido_paterno": "ROJAS",
        "apellido_materno": "MENDOZA",
        "dni": "99000002",
        "fecha_nacimiento": "22/08/2008",
        "sexo": "MASCULINO",
        "ubigeo": "150102",
        "departamento": "JUNIN",
        "provincia": "HUANCAYO",
    },
    {
        "nombres": "ROSA MILAGROS",
        "apellido_paterno": "TORRES",
        "apellido_materno": "VASQUEZ",
        "dni": "99000003",
        "fecha_nacimiento": "05/06/2001",
        "sexo": "FEMENINO",
        "ubigeo": "150103",
        "departamento": "JUNIN",
        "provincia": "HUANCAYO",
    },
]


class StubOCRAdapter(OCRAdapter):
    @property
    def provider_name(self) -> str:
        return "stub-ocr"

    def extract(self, image_bytes: bytes, hint: Optional[str] = None) -> OCRResult:
        # Rotar entre los 3 perfiles sinteticos por hash de imagen (reproducible)
        h = int(hashlib.sha256(image_bytes).hexdigest()[:8], 16)
        profile = _SYNTHETIC_PROFILES[h % len(_SYNTHETIC_PROFILES)]

        # Si el hint sugiere problemas, degradamos confidence
        warnings = []
        base_conf = 0.95
        if hint and "blurry" in hint.lower():
            base_conf = 0.65
            warnings.append("Imagen borrosa; confidence reducida")
        if hint and "dark" in hint.lower():
            base_conf = 0.55
            warnings.append("Iluminacion insuficiente; confidence reducida")
        if hint and "invalid" in hint.lower():
            return OCRResult(
                doc_type="unknown",
                extracted={},
                confidence={},
                warnings=["No se detecto un documento valido"],
                face_detected=False,
            )

        log.info("[STUB OCR] Extraccion para hint=%r -> DNI %s", hint, profile["dni"])

        return OCRResult(
            doc_type="dni",
            extracted=dict(profile),
            confidence={k: base_conf for k in profile.keys()},
            raw_text=" ".join(profile.values()),
            face_detected=True,
            warnings=warnings,
        )
