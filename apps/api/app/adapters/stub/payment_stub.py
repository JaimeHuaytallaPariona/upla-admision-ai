"""Stub de PaymentAdapter — mock de transacciones bancarias.

Que simula:
  - Validacion contra un diccionario en memoria de transacciones sinteticas
  - Siempre acepta operation_numbers con formato BBCP-XXXXXXX, BBVA-XXXXXXX, SCB-XXXXXXX
  - Rechaza operation_numbers vacios o con formato invalido

Para pasar a produccion: reemplazar por adapters reales de BCP, BBVA, Caja UPLA
contra sus APIs (o parseo de archivos CSV diarios si no hay API).
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta
from typing import Optional

from app.adapters.base import PaymentAdapter, PaymentValidation

log = logging.getLogger(__name__)

_VALID_PREFIXES = ("BBCP-", "BBVA-", "SCB-", "BNP-", "IBK-")
_OP_REGEX = re.compile(r"^(BBCP|BBVA|SCB|BNP|IBK)-\d{7,10}$")

# Transacciones preconfiguradas para casos de demo
_PRECOMPUTED = {
    "BBCP-0000012345": PaymentValidation(
        valid=True, operation_number="BBCP-0000012345",
        amount=150.0, currency="PEN",
        paid_at=datetime(2026, 11, 16, 15, 7),
        provider="BCP",
        matched_concept="ADMISION F. CIENCIAS DE LA SALUD PRESENCIAL",
    ),
    "BBVA-0000067890": PaymentValidation(
        valid=True, operation_number="BBVA-0000067890",
        amount=150.0, currency="PEN",
        paid_at=datetime(2026, 11, 18, 11, 32),
        provider="BBVA",
        matched_concept="ADMISION F. INGENIERIAS PRESENCIAL",
    ),
    "SCB-0000054321": PaymentValidation(
        valid=True, operation_number="SCB-0000054321",
        amount=200.0, currency="PEN",
        paid_at=datetime(2026, 11, 20, 9, 15),
        provider="Scotiabank",
        matched_concept="ADMISION F. CIENCIAS DE LA SALUD - MAYORES 30",
    ),
}


class StubPaymentAdapter(PaymentAdapter):
    def validate(self, operation_number: str, expected_amount: float,
                 expected_currency: str = "PEN") -> PaymentValidation:
        if not operation_number or not _OP_REGEX.match(operation_number):
            return PaymentValidation(
                valid=False, operation_number=operation_number or "",
                amount=0.0, currency=expected_currency, paid_at=None,
                provider="stub",
                reason="Formato de N. operacion invalido. "
                       "Esperado: BBCP-XXXXXXX, BBVA-XXXXXXX, SCB-XXXXXXX, BNP-XXXXXXX o IBK-XXXXXXX",
            )

        # Pre-cargado?
        if operation_number in _PRECOMPUTED:
            precomputed = _PRECOMPUTED[operation_number]
            if abs(precomputed.amount - expected_amount) > 0.01:
                return PaymentValidation(
                    valid=False, operation_number=operation_number,
                    amount=precomputed.amount, currency=precomputed.currency,
                    paid_at=precomputed.paid_at, provider=precomputed.provider,
                    reason=f"Monto incorrecto. Esperado S/ {expected_amount:.2f}, "
                           f"recibido S/ {precomputed.amount:.2f}",
                )
            log.info("[STUB Payment] Validacion OK (precomputed): %s", operation_number)
            return precomputed

        # Fallback generico: aceptamos cualquier N. valido con el monto esperado
        provider_code = operation_number.split("-")[0]
        provider_name = {
            "BBCP": "BCP", "BBVA": "BBVA", "SCB": "Scotiabank",
            "BNP": "BNP", "IBK": "Interbank",
        }.get(provider_code, "stub")
        log.info("[STUB Payment] Validacion OK (generica): %s", operation_number)
        return PaymentValidation(
            valid=True, operation_number=operation_number,
            amount=expected_amount, currency=expected_currency,
            paid_at=datetime.utcnow(),
            provider=provider_name,
            matched_concept="ADMISION UPLA",
        )

    def list_recent(self, dni: str, days: int = 30) -> list[PaymentValidation]:
        # Stub: devolvemos las precomputadas si el DNI pertenece a los demos
        demo_dnis = {"99000001", "99000002", "99000003"}
        if dni not in demo_dnis:
            return []
        return list(_PRECOMPUTED.values())
