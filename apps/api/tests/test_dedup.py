"""Tests del deduplicador de webhooks."""
import time
from app.messaging.dedup import WebhookDeduplicator


def test_seen_new_key_returns_false():
    d = WebhookDeduplicator()
    assert d.seen("new-key") is False


def test_mark_then_seen_returns_true():
    d = WebhookDeduplicator()
    d.mark("abc")
    assert d.seen("abc") is True


def test_ttl_expires_key():
    d = WebhookDeduplicator(ttl_seconds=0)  # TTL 0 → vence al instante
    d.mark("xyz")
    time.sleep(0.01)
    assert d.seen("xyz") is False


def test_lru_evicts_oldest():
    d = WebhookDeduplicator(max_size=2, ttl_seconds=600)
    d.mark("a")
    d.mark("b")
    d.mark("c")
    # "a" debe haber sido evictado
    assert d.seen("a") is False
    assert d.seen("b") is True
    assert d.seen("c") is True


def test_empty_key_noop():
    d = WebhookDeduplicator()
    assert d.seen("") is False
    assert d.seen(None) is False
    d.mark(None)  # no debe explotar
    assert d.size() == 0
