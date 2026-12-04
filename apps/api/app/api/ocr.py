"""Endpoint OCR DNI — Eje 5.

POST /api/v1/ocr/dni con upload multipart (image file).
Delega al OCRAdapter configurado (stub por default, provider real cuando se swap).

Flag: eje5.ocr.enabled — si OFF, devuelve 503
Limite: eje5.ocr.max_image_size_mb (default 10MB)
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.adapters.factory import get_ocr
from app.config.features import is_enabled, get_flag

router = APIRouter(prefix="/ocr", tags=["ocr"])
log = logging.getLogger(__name__)


@router.post("/dni")
async def ocr_dni(image: UploadFile = File(...)):
    """Extrae datos de un DNI peruano desde una imagen.

    Request: multipart/form-data con campo 'image' (JPEG/PNG)
    Response:
      - doc_type: "dni"
      - extracted: {nombres, apellido_paterno, apellido_materno, dni, fecha_nacimiento, ...}
      - confidence: {<campo>: 0..1}
      - overall_confidence: float
      - warnings: [str]
    """
    if not is_enabled("eje5.ocr.enabled"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OCR deshabilitado (flag eje5.ocr.enabled=false)",
        )

    max_mb = int(get_flag("eje5.ocr.max_image_size_mb", 10) or 10)
    contents = await image.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > max_mb:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Imagen demasiado grande ({size_mb:.1f}MB > {max_mb}MB)",
        )

    adapter = get_ocr()
    try:
        result = adapter.extract(contents, hint=image.filename)
    except Exception as e:
        log.exception(f"Error en OCR: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error de OCR: {str(e)[:200]}",
        )

    return {
        "doc_type": result.doc_type,
        "extracted": result.extracted,
        "confidence": result.confidence,
        "overall_confidence": result.overall_confidence,
        "face_detected": result.face_detected,
        "warnings": result.warnings,
        "provider": adapter.provider_name,
    }
