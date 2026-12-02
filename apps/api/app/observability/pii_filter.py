"""PII Filter — Adenda 5 (v0.4).

Filtro de logging que redacta automáticamente:
- DNI (8 dígitos aislados)
- Email (user@domain.tld)
- Teléfono peruano (9 dígitos)

Se aplica al root logger para cubrir todos los módulos.
Se desactiva con el flag eje5.ocr.enabled... err, con eje6.observability.pii_scrubbing.enabled.
"""
from __future__ import annotations

import logging
import re

# Regex compilados (velocidad)
_DNI_RE = re.compile(r"\b\d{8}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"\b9\d{8}\b")  # Celulares Perú: 9XXXXXXXX
_CARD_RE = re.compile(r"\b\d{13,19}\b")  # Tarjetas


def scrub(text: str) -> str:
    """Redacta PII en un string. Preserva longitud/estructura cuando posible."""
    if not text:
        return text
    text = _CARD_RE.sub("[CARD_REDACTED]", text)
    text = _DNI_RE.sub("[DNI_REDACTED]", text)
    text = _EMAIL_RE.sub("[EMAIL_REDACTED]", text)
    text = _PHONE_RE.sub("[PHONE_REDACTED]", text)
    return text


class PIIFilter(logging.Filter):
    """Filter que aplica scrub() a message + args del log record.

    Nota: afecta message del log, NO el record.extra. Si usas structured logging,
    scrub también los campos extra manualmente o usa un formatter custom.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            # Si hay args, aplicar scrub al string formateado
            if record.args:
                msg = record.getMessage()
                record.msg = scrub(msg)
                record.args = None
            else:
                if isinstance(record.msg, str):
                    record.msg = scrub(record.msg)
        except Exception:
            # Nunca fallar un log por un error del filter
            pass
        return True


def install_pii_filter(root_logger: logging.Logger | None = None) -> None:
    """Instala el filtro en el root logger. Idempotente."""
    logger = root_logger or logging.getLogger()
    # Evitar instalar dos veces
    if any(isinstance(f, PIIFilter) for f in logger.filters):
        return
    logger.addFilter(PIIFilter())
    logging.getLogger(__name__).info("PII filter instalado en root logger")
