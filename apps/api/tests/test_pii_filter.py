"""Tests del PII scrubbing filter — Adenda 5."""
from app.observability.pii_filter import scrub


def test_scrub_dni():
    assert scrub("Mi DNI es 12345678") == "Mi DNI es [DNI_REDACTED]"


def test_scrub_email():
    out = scrub("Contacto juan@gmail.com para info")
    assert "[EMAIL_REDACTED]" in out
    assert "juan@gmail.com" not in out


def test_scrub_phone():
    # Celulares peruanos: 9XXXXXXXX
    assert scrub("Mi celular 987654321") == "Mi celular [PHONE_REDACTED]"


def test_scrub_card():
    out = scrub("Tarjeta 4532015112830366")
    assert "[CARD_REDACTED]" in out
    assert "4532015112830366" not in out


def test_scrub_multiple_pii():
    msg = "DNI 12345678, email a@b.com, tel 912345678"
    out = scrub(msg)
    assert "[DNI_REDACTED]" in out
    assert "[EMAIL_REDACTED]" in out
    assert "[PHONE_REDACTED]" in out
    assert "12345678" not in out


def test_scrub_preserves_non_pii():
    out = scrub("El código SGC-FC-PADM-01 es importante")
    assert "SGC-FC-PADM-01" in out
    assert "código" in out


def test_scrub_empty_and_none():
    assert scrub("") == ""
    assert scrub(None) == None
