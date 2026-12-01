"""Deduplicador de webhooks — LRU + TTL en memoria.

Meta reenvia webhooks si no responde 200 en <20s. Si nuestro procesamiento
tarda mas, nos llegara el mismo mensaje varias veces con el mismo meta_message_id.
Este modulo evita re-procesar: si vemos un meta_message_id ya visto dentro de
`ttl_seconds`, devolvemos True (duplicado).

Implementacion in-memory (OK para stub + single-replica). Para produccion con
multi-replica: swap a Redis con SETNX + EXPIRE (misma interfaz).
"""
from __future__ import annotations

import logging
import time
from collections import OrderedDict
from threading import RLock
from typing import Optional

log = logging.getLogger(__name__)


class WebhookDeduplicator:
    """LRU con TTL — thread-safe.

    Ejemplo:
        d = WebhookDeduplicator(max_size=10_000, ttl_seconds=300)
        if d.seen("meta-msg-123"):
            return "duplicado, ignorado"
        d.mark("meta-msg-123")
        # ... procesar ...
    """

    def __init__(self, max_size: int = 10_000, ttl_seconds: int = 300):
        self._max_size = max_size
        self._ttl = ttl_seconds
        self._store: OrderedDict[str, float] = OrderedDict()
        self._lock = RLock()

    def _gc(self) -> None:
        """Elimina entradas vencidas. Debe llamarse con lock."""
        now = time.time()
        keys_to_drop = []
        for k, ts in self._store.items():
            if now - ts > self._ttl:
                keys_to_drop.append(k)
            else:
                break  # OrderedDict: resto es mas reciente
        for k in keys_to_drop:
            self._store.pop(k, None)

    def seen(self, key: Optional[str]) -> bool:
        """Devuelve True si el key ya fue visto (y no vencido)."""
        if not key:
            return False
        with self._lock:
            self._gc()
            if key in self._store:
                ts = self._store[key]
                if time.time() - ts <= self._ttl:
                    return True
            return False

    def mark(self, key: Optional[str]) -> None:
        """Marca el key como visto. Si ya existe, actualiza el timestamp."""
        if not key:
            return
        with self._lock:
            # Mover al final (mas reciente)
            self._store.pop(key, None)
            self._store[key] = time.time()
            # Mantener tamaño
            while len(self._store) > self._max_size:
                self._store.popitem(last=False)

    def size(self) -> int:
        with self._lock:
            return len(self._store)

    def clear(self) -> None:
        """Solo para tests."""
        with self._lock:
            self._store.clear()


# Instancia global singleton — todos los webhooks comparten el mismo dedup
dedup = WebhookDeduplicator(max_size=10_000, ttl_seconds=300)
