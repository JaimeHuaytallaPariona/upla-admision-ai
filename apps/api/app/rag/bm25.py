"""BM25 index lightweight — Adenda 4 (v0.4).

Implementación pura Python de BM25 para hybrid search contra pgvector.
Sin dependencias nuevas (usa solo stdlib).

Uso típico:
    from app.rag.bm25 import BM25Index
    idx = BM25Index(k1=1.5, b=0.75)
    idx.fit(docs)  # docs: list[dict] con 'id' y 'text'
    scores = idx.score("mi query")  # dict[doc_id, score]
    top_n = idx.search("mi query", top_k=20)

Se re-indexa al startup del backend (cheap para <5k chunks).
"""
from __future__ import annotations

import logging
import math
import re
import unicodedata
from collections import Counter, defaultdict
from typing import Any

log = logging.getLogger(__name__)

# Stopwords mínimas en español para no contaminar el scoring
_STOPWORDS = {
    "a", "al", "ante", "bajo", "con", "contra", "de", "del", "desde", "en",
    "entre", "hacia", "hasta", "para", "por", "segun", "sin", "sobre", "tras",
    "el", "la", "los", "las", "un", "una", "unos", "unas",
    "y", "o", "u", "e", "ni", "pero", "mas", "mas", "sino", "aunque",
    "que", "quien", "cual", "cuales", "cuyo", "cuyas",
    "ser", "estar", "haber", "es", "son", "era", "eran", "fue", "fueron",
    "si", "no",
    "cuando", "donde", "como", "porque", "pues",
    "mi", "tu", "su", "nuestro", "vuestro",
    "me", "te", "se", "nos", "os", "le", "les",
}

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def _strip_accents(s: str) -> str:
    """Normaliza acentos para coincidencia (ñ se preserva en NFC)."""
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def tokenize(text: str) -> list[str]:
    """Lowercase + strip accents + split + filter stopwords + min len 2."""
    if not text:
        return []
    normalized = _strip_accents(text.lower())
    raw_tokens = _TOKEN_RE.findall(normalized)
    return [t for t in raw_tokens if len(t) >= 2 and t not in _STOPWORDS]


class BM25Index:
    """Índice BM25 en memoria. Construido una vez al startup del backend."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._doc_ids: list[str] = []
        self._doc_lens: list[int] = []
        self._term_freqs: list[Counter] = []
        self._doc_freq: Counter = Counter()
        self._idf: dict[str, float] = {}
        self._avgdl: float = 0.0
        self._fitted: bool = False

    def fit(self, docs: list[dict[str, Any]]) -> None:
        """Index docs. Cada doc debe tener 'id' y 'text' (opcionalmente 'citation')."""
        self._doc_ids = []
        self._doc_lens = []
        self._term_freqs = []
        self._doc_freq = Counter()

        for doc in docs:
            doc_id = doc.get("id")
            if doc_id is None:
                continue
            text_parts = [doc.get("text", "")]
            # Añadir citation para capturar códigos como "SGC-FC-PADM-01"
            if doc.get("citation"):
                text_parts.append(str(doc["citation"]))
            # Metadata también puede tener codes
            meta = doc.get("metadata") or {}
            for k in ("article", "citation", "source_code"):
                if meta.get(k):
                    text_parts.append(str(meta[k]))
            text = " ".join(text_parts)
            tokens = tokenize(text)
            tf = Counter(tokens)
            self._doc_ids.append(doc_id)
            self._doc_lens.append(len(tokens))
            self._term_freqs.append(tf)
            for term in tf.keys():
                self._doc_freq[term] += 1

        N = len(self._doc_ids)
        if N == 0:
            self._fitted = False
            return
        self._avgdl = sum(self._doc_lens) / N if self._doc_lens else 0.0

        # Precomputar IDF para cada término
        self._idf = {}
        for term, df in self._doc_freq.items():
            # IDF Okapi BM25 (sin el log negativo)
            self._idf[term] = math.log((N - df + 0.5) / (df + 0.5) + 1.0)

        self._fitted = True
        log.info(
            f"BM25Index: {N} docs, vocabulario={len(self._doc_freq)}, avgdl={self._avgdl:.1f}"
        )

    def is_fitted(self) -> bool:
        return self._fitted

    def score(self, query: str) -> dict[str, float]:
        """Devuelve {doc_id: bm25_score} para la query. Solo docs con score > 0."""
        if not self._fitted:
            return {}
        q_tokens = tokenize(query)
        if not q_tokens:
            return {}

        scores: dict[str, float] = {}
        for i, (doc_id, dl, tf) in enumerate(zip(self._doc_ids, self._doc_lens, self._term_freqs)):
            s = 0.0
            for q in q_tokens:
                freq = tf.get(q, 0)
                if freq == 0:
                    continue
                idf = self._idf.get(q, 0.0)
                num = freq * (self.k1 + 1)
                denom = freq + self.k1 * (1 - self.b + self.b * (dl / self._avgdl if self._avgdl else 1.0))
                s += idf * (num / denom)
            if s > 0:
                scores[doc_id] = s
        return scores

    def search(self, query: str, top_k: int = 20) -> list[tuple[str, float]]:
        """Devuelve [(doc_id, score)] ordenado desc, truncado a top_k."""
        scores = self.score(query)
        return sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
