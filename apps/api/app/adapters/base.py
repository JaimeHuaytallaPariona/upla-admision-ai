"""Interfaces abstractas para servicios externos — contrato swap-ready.

Cada interfaz define el contrato minimo que debe cumplir cualquier
implementacion (stub, mock o real). Los agentes y endpoints de la app
NUNCA deben importar implementaciones concretas — solo estas interfaces
+ el factory (ver `factory.py`).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional


# ============================================================================
# VALUE OBJECTS — compartidos por multiples adapters
# ============================================================================


class Role(str, Enum):
    """Roles del sistema. Fijados aqui como fuente unica de verdad."""

    ANONYMOUS = "anonymous"       # Visitante sin autenticar
    POSTULANTE = "postulante"     # Postulante autenticado (ve su propia info)
    STAFF = "staff"               # Personal de Admision (ve info agregada + riesgos)
    ADMIN = "admin"               # Admin / Jefatura (ve todo + configuracion)


@dataclass(frozen=True)
class Identity:
    """Identidad de usuario tras autenticacion."""

    user_id: str                        # Identificador unico estable
    role: Role                          # Rol activo
    display_name: str                   # Nombre a mostrar
    email: Optional[str] = None
    dni: Optional[str] = None           # Solo para rol POSTULANTE (su propio DNI)
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_authenticated(self) -> bool:
        return self.role != Role.ANONYMOUS

    def can_see_sensitivity(self, sensitivity: str) -> bool:
        """Decide si esta identidad puede ver chunks con el sensitivity dado."""
        if sensitivity == "public":
            return True
        if sensitivity == "authenticated_only":
            return self.role in (Role.POSTULANTE, Role.STAFF, Role.ADMIN)
        if sensitivity == "internal_only":
            return self.role in (Role.STAFF, Role.ADMIN)
        return False  # fail-closed por default

    @classmethod
    def anonymous(cls) -> "Identity":
        return cls(user_id="anon", role=Role.ANONYMOUS, display_name="Visitante")


@dataclass(frozen=True)
class Message:
    """Mensaje entrante o saliente por cualquier canal."""

    channel: Literal["web", "whatsapp", "email", "sms"]
    direction: Literal["inbound", "outbound"]
    from_id: str                        # Telefono, email, session_id web
    to_id: str                          # Mismo esquema
    content: str
    media_urls: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class OCRResult:
    """Resultado de extraer datos de un documento (DNI, por ahora)."""

    doc_type: Literal["dni", "ce", "pasaporte", "unknown"]
    extracted: dict[str, str]           # Campos extraidos (nombres, apellidos, dni, fecha_nac, ...)
    confidence: dict[str, float]        # Confidence 0-1 por campo
    raw_text: str = ""                  # Texto completo OCRizado
    face_detected: bool = False         # Si se detecto cara en la imagen
    warnings: list[str] = field(default_factory=list)

    @property
    def overall_confidence(self) -> float:
        if not self.confidence:
            return 0.0
        return sum(self.confidence.values()) / len(self.confidence)


@dataclass(frozen=True)
class PaymentValidation:
    """Resultado de validar un pago contra el proveedor."""

    valid: bool
    operation_number: str
    amount: float
    currency: str
    paid_at: Optional[datetime]
    provider: str                       # "BBVA", "BCP", "Scotiabank", "stub", ...
    matched_concept: Optional[str] = None  # ej. "ADMISION F. CIENCIAS DE LA SALUD"
    reason: Optional[str] = None        # Si no valido, por que


# ============================================================================
# INTERFACES
# ============================================================================


class AuthAdapter(ABC):
    """Contrato de autenticacion y autorizacion."""

    @abstractmethod
    def verify_token(self, token: str) -> Optional[Identity]:
        """Valida un token (JWT, OIDC, lo que sea) y devuelve la identidad.

        Retorna None si el token es invalido o esta expirado.
        """

    @abstractmethod
    def login(self, username: str, password: str) -> Optional[tuple[str, Identity]]:
        """Para flujo stub/local: retorna (token, identity) si credenciales OK.

        En adapters reales (OIDC) este metodo puede no estar soportado;
        se usa el flujo redirect-based en su lugar. Devuelve None si no OK.
        """

    @abstractmethod
    def logout(self, token: str) -> None:
        """Invalida un token. Implementaciones que no soporten revocation
        pueden hacer no-op (JWT stateless, por ejemplo)."""

    @abstractmethod
    def refresh(self, refresh_token: str) -> Optional[tuple[str, str]]:
        """Devuelve (new_access_token, new_refresh_token) o None si no se puede."""


class MessagingAdapter(ABC):
    """Contrato de envio/recepcion de mensajes por canal externo."""

    @abstractmethod
    def send(self, message: Message) -> bool:
        """Envia un mensaje saliente. Retorna True si el proveedor acepto el envio."""

    @abstractmethod
    def verify_webhook_signature(self, body: bytes, headers: dict[str, str]) -> bool:
        """Verifica que un webhook entrante sea autentico del proveedor."""

    @abstractmethod
    def parse_incoming(self, body: bytes, headers: dict[str, str]) -> list[Message]:
        """Convierte el payload del webhook en una lista de Message estandarizados."""

    @property
    @abstractmethod
    def channel(self) -> Literal["whatsapp", "email", "sms"]:
        """Canal que implementa este adapter."""


class OCRAdapter(ABC):
    """Contrato de OCR sobre documentos (DNI inicialmente)."""

    @abstractmethod
    def extract(self, image_bytes: bytes, hint: Optional[str] = None) -> OCRResult:
        """Extrae datos del documento. `hint` puede guiar (ej. 'dni_frontal').

        Debe tolerar imagenes de baja calidad: retorna OCRResult con warnings
        en lugar de lanzar excepcion.
        """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Nombre identificable del proveedor para logs y metricas."""


class PaymentAdapter(ABC):
    """Contrato de validacion de pagos."""

    @abstractmethod
    def validate(self, operation_number: str, expected_amount: float,
                 expected_currency: str = "PEN") -> PaymentValidation:
        """Valida un pago por N. operacion contra el proveedor."""

    @abstractmethod
    def list_recent(self, dni: str, days: int = 30) -> list[PaymentValidation]:
        """Lista pagos recientes asociados a un DNI (si el proveedor lo soporta)."""


class DataSourceAdapter(ABC):
    """Contrato de acceso a datos operativos (postulantes, inscripciones, resultados).

    Separado del vector store (que es parte del RAG, no de los datos operativos).
    """

    @abstractmethod
    def get_postulante_by_dni(self, dni: str) -> Optional[dict[str, Any]]:
        """Devuelve el registro del postulante o None si no existe."""

    @abstractmethod
    def create_inscripcion(self, data: dict[str, Any]) -> str:
        """Crea una inscripcion y devuelve el codigo generado (ej. UPLA-2026-XXXXXX)."""

    @abstractmethod
    def get_resultado(self, dni: str, proceso: Optional[str] = None) -> Optional[dict[str, Any]]:
        """Devuelve el resultado del postulante en el proceso dado (o el ultimo)."""

    @abstractmethod
    def count_inscripciones(self, filters: Optional[dict[str, Any]] = None) -> int:
        """Cuenta inscripciones con los filtros dados. Para analytics."""

    @abstractmethod
    def list_inscripciones(self, filters: Optional[dict[str, Any]] = None,
                            limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """Lista inscripciones paginadas. Para panel admin."""

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Nombre identificable de la fuente de datos."""
