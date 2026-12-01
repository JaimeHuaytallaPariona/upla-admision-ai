"""Adapter layer — contratos swap-ready para servicios externos.

v0.3 — Día 1 · fundacional transversal.

Todo servicio externo (auth, mensajería, OCR, pagos, data source) se consume
a través de una interfaz definida en `base.py`. Las implementaciones concretas
(stubs para desarrollo, reales para producción) viven en subpaquetes y se
activan por configuración en `config/adapters.yaml`.

El cambio de stub a real NO requiere tocar código de agentes ni de endpoints:
solo configuración y variables de entorno.
"""
from app.adapters.base import (
    AuthAdapter,
    MessagingAdapter,
    OCRAdapter,
    PaymentAdapter,
    DataSourceAdapter,
    Identity,
    Message,
    OCRResult,
    PaymentValidation,
)
from app.adapters.factory import get_auth, get_messaging, get_ocr, get_payment, get_datasource

__all__ = [
    # Interfaces
    "AuthAdapter",
    "MessagingAdapter",
    "OCRAdapter",
    "PaymentAdapter",
    "DataSourceAdapter",
    # Value objects
    "Identity",
    "Message",
    "OCRResult",
    "PaymentValidation",
    # Factory functions
    "get_auth",
    "get_messaging",
    "get_ocr",
    "get_payment",
    "get_datasource",
]
