"""Tests del PII scrubbing filter — Adenda 5.

Todos los fixtures de PII usan valores del rango sintético del proyecto:
- DNIs en 99XXXXXX (fuera de RENIEC)
- Emails en @test.synthetic.upla.local (dominio ficticio)
- Celulares 999999XXX (bloque reservado)
Conformidad con Ley N.° 29733.
"""
from app.observability.pii_filter import scrub


def test_scrub_dni():
    assert scrub("Mi DNI es 99123456") == "Mi DNI es [DNI_REDACTED]"


def test_scrub_email():
    out = scrub("Contacto juan@test.synthetic.upla.local para info")
    assert "[EMAIL_REDACTED]" in out
    assert "juan@test.synthetic.upla.local" not in out


def test_scrub_phone():
    # Celulares peruanos: 9XXXXXXXX
    assert scrub("Mi celular 999999678") == "Mi celular [PHONE_REDACTED]"


def test_scrub_card():
    out = scrub("Tarjeta 4532015112830366")
    assert "[CARD_REDACTED]" in out
    assert "4532015112830366" not in out


def test_scrub_multiple_pii():
    msg = "DNI 99123456, email a@test.synthetic.upla.local, tel 999999678"
    out = scrub(msg)
    assert "[DNI_REDACTED]" in out
    assert "[EMAIL_REDACTED]" in out
    assert "[PHONE_REDACTED]" in out
    assert "99123456" not in out


def test_scrub_preserves_non_pii():
    out = scrub("El código SGC-FC-PADM-01 es importante")
    assert "SGC-FC-PADM-01" in out
    assert "código" in out


def test_scrub_empty_and_none():
    assert scrub("") == ""
    assert scrub(None) == None
