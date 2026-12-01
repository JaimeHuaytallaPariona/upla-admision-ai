"""Tests del endpoint OCR — Eje 5."""
import io
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _fake_image(filename="dni_test.jpg", size_bytes=1024):
    return (filename, io.BytesIO(b"\x00" * size_bytes), "image/jpeg")


@pytest.fixture(autouse=True)
def _enable_ocr(monkeypatch):
    monkeypatch.setenv("FLAG_EJE5_OCR_ENABLED", "true")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None


def test_ocr_flag_off_returns_503(monkeypatch):
    monkeypatch.setenv("FLAG_EJE5_OCR_ENABLED", "false")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None

    r = client.post("/api/v1/ocr/dni", files={"image": _fake_image()})
    assert r.status_code == 503


def test_ocr_extracts_dni_fields():
    r = client.post("/api/v1/ocr/dni", files={"image": _fake_image()})
    assert r.status_code == 200
    data = r.json()
    assert data["doc_type"] == "dni"
    assert "dni" in data["extracted"]
    assert len(data["extracted"]["dni"]) == 8
    assert data["overall_confidence"] > 0


def test_ocr_too_large_returns_413():
    # 11MB (sobre el limite de 10MB)
    big = _fake_image(size_bytes=11 * 1024 * 1024)
    r = client.post("/api/v1/ocr/dni", files={"image": big})
    assert r.status_code == 413


def test_ocr_no_image_returns_422():
    r = client.post("/api/v1/ocr/dni")
    assert r.status_code == 422
