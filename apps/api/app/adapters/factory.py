"""Factory de adapters — lee la configuracion y devuelve la implementacion activa.

Patron singleton por tipo de adapter. Thread-safe (uso de lru_cache).

Para cambiar de stub a real: editar `app/config/adapters.yaml` y las variables
de entorno correspondientes. NO se toca ningun import en el codigo de agentes.
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from app.adapters.base import (
    AuthAdapter,
    DataSourceAdapter,
    MessagingAdapter,
    OCRAdapter,
    PaymentAdapter,
)
from app.config.features import load_adapters_config

log = logging.getLogger(__name__)

# ============================================================================
# REGISTRY — mapea nombre logico -> clase importable
# ============================================================================

_AUTH_REGISTRY: dict[str, str] = {
    "stub": "app.adapters.stub.auth_stub.StubAuthAdapter",
    # Post-v0.3: "azure_ad": "app.adapters.real.auth_azure_ad.AzureADAuthAdapter",
    # Post-v0.3: "google": "app.adapters.real.auth_google.GoogleAuthAdapter",
    # Post-v0.3: "keycloak": "app.adapters.real.auth_keycloak.KeycloakAuthAdapter",
}

_MESSAGING_REGISTRY: dict[str, str] = {
    "stub_whatsapp": "app.adapters.stub.messaging_stub.StubWhatsAppAdapter",
    # Post-v0.3: "meta_whatsapp": "app.adapters.real.messaging_meta.MetaWhatsAppAdapter",
    # Post-v0.3: "sendgrid_email": "app.adapters.real.messaging_sendgrid.SendGridAdapter",
    # Post-v0.3: "twilio_sms": "app.adapters.real.messaging_twilio.TwilioAdapter",
}

_OCR_REGISTRY: dict[str, str] = {
    "stub": "app.adapters.stub.ocr_stub.StubOCRAdapter",
    # Post-v0.3: "aws_textract": "app.adapters.real.ocr_textract.TextractOCRAdapter",
    # Post-v0.3: "azure_docintel": "app.adapters.real.ocr_azure.AzureDocIntelAdapter",
    # Post-v0.3: "google_vision": "app.adapters.real.ocr_google.GoogleVisionAdapter",
}

_PAYMENT_REGISTRY: dict[str, str] = {
    "stub": "app.adapters.stub.payment_stub.StubPaymentAdapter",
    # Post-v0.3: "bcp": "app.adapters.real.payment_bcp.BCPPaymentAdapter",
    # Post-v0.3: "bbva": "app.adapters.real.payment_bbva.BBVAPaymentAdapter",
    # Post-v0.3: "caja_upla": "app.adapters.real.payment_caja_upla.CajaUPLAAdapter",
}

_DATASOURCE_REGISTRY: dict[str, str] = {
    "synthetic": "app.adapters.stub.datasource_synthetic.SyntheticDataSource",
    # Post-v0.3: "upla_crm": "app.adapters.real.datasource_upla_crm.UPLACRMAdapter",
}


# ============================================================================
# IMPORT DINAMICO
# ============================================================================


def _import_class(dotted: str) -> type:
    """Importa una clase a partir de su ruta punteada."""
    module_path, class_name = dotted.rsplit(".", 1)
    import importlib
    module = importlib.import_module(module_path)
    return getattr(module, class_name)


def _instantiate(registry: dict[str, str], key: str, config: dict[str, Any]) -> Any:
    if key not in registry:
        available = ", ".join(sorted(registry.keys()))
        raise ValueError(
            f"Adapter '{key}' no registrado. Disponibles: {available}. "
            f"Para agregar un adapter real, extender el registry en "
            f"app/adapters/factory.py"
        )
    cls = _import_class(registry[key])
    log.info("Instanciando adapter '%s' -> %s", key, registry[key])
    return cls(**config) if config else cls()


# ============================================================================
# FACTORY — con cache por tipo (singleton)
# ============================================================================


@lru_cache(maxsize=1)
def get_auth() -> AuthAdapter:
    cfg = load_adapters_config()
    return _instantiate(_AUTH_REGISTRY, cfg["auth"]["impl"], cfg["auth"].get("config", {}))


@lru_cache(maxsize=1)
def get_messaging() -> MessagingAdapter:
    cfg = load_adapters_config()
    return _instantiate(_MESSAGING_REGISTRY, cfg["messaging"]["impl"], cfg["messaging"].get("config", {}))


@lru_cache(maxsize=1)
def get_ocr() -> OCRAdapter:
    cfg = load_adapters_config()
    return _instantiate(_OCR_REGISTRY, cfg["ocr"]["impl"], cfg["ocr"].get("config", {}))


@lru_cache(maxsize=1)
def get_payment() -> PaymentAdapter:
    cfg = load_adapters_config()
    return _instantiate(_PAYMENT_REGISTRY, cfg["payment"]["impl"], cfg["payment"].get("config", {}))


@lru_cache(maxsize=1)
def get_datasource() -> DataSourceAdapter:
    cfg = load_adapters_config()
    return _instantiate(_DATASOURCE_REGISTRY, cfg["datasource"]["impl"], cfg["datasource"].get("config", {}))


def reset_cache() -> None:
    """Limpia el cache del factory. Util en tests y al recargar config."""
    get_auth.cache_clear()
    get_messaging.cache_clear()
    get_ocr.cache_clear()
    get_payment.cache_clear()
    get_datasource.cache_clear()
