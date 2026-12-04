"""Definiciones de metricas Prometheus + helpers de timing.

Todas las metricas usan prefijo `upla_` para que sean facilmente filtrables
en Grafana contra metricas de sistema (python_, process_, http_server_).
"""
from __future__ import annotations

from contextlib import contextmanager
from time import perf_counter
from typing import Iterator

from prometheus_client import Counter, Histogram

# ============================================================================
# BUCKETS ESTANDAR
# ============================================================================

# Latencia en segundos para endpoints HTTP, agentes y LLM
_LATENCY_BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0)

# Buckets para conteos de chunks recuperados
_CHUNK_BUCKETS = (1, 2, 3, 5, 10, 20, 50, 100)

# Buckets para tokens LLM
_TOKEN_BUCKETS = (10, 50, 100, 250, 500, 1000, 2500, 5000, 10000)


# ============================================================================
# HTTP (endpoints FastAPI)
# ============================================================================

http_requests = Counter(
    "upla_http_requests_total",
    "Total de requests HTTP recibidos",
    labelnames=["method", "path", "status"],
)

http_duration = Histogram(
    "upla_http_request_duration_seconds",
    "Duracion de requests HTTP en segundos",
    labelnames=["method", "path"],
    buckets=_LATENCY_BUCKETS,
)


# ============================================================================
# AGENTES
# ============================================================================

agent_invocations = Counter(
    "upla_agent_invocations_total",
    "Invocaciones por agente especializado",
    labelnames=["agent", "intent"],
)

agent_duration = Histogram(
    "upla_agent_duration_seconds",
    "Tiempo de respuesta por agente",
    labelnames=["agent"],
    buckets=_LATENCY_BUCKETS,
)

handoff_total = Counter(
    "upla_handoff_total",
    "Derivaciones a asesor humano",
    labelnames=["reason"],
)

intent_classifications = Counter(
    "upla_intent_classifications_total",
    "Clasificaciones de intencion (heuristica vs LLM)",
    labelnames=["intent", "mechanism"],
)


# ============================================================================
# RAG
# ============================================================================

rag_duration = Histogram(
    "upla_rag_retrieval_duration_seconds",
    "Tiempo de recuperacion vectorial",
    labelnames=["source_type"],
    buckets=_LATENCY_BUCKETS,
)

rag_chunks = Histogram(
    "upla_rag_chunks_retrieved",
    "Cantidad de chunks recuperados por query",
    labelnames=["source_type"],
    buckets=_CHUNK_BUCKETS,
)


# ============================================================================
# LLM
# ============================================================================

llm_duration = Histogram(
    "upla_llm_duration_seconds",
    "Tiempo de respuesta del LLM",
    labelnames=["model", "operation"],
    buckets=_LATENCY_BUCKETS,
)

llm_tokens = Counter(
    "upla_llm_tokens_total",
    "Tokens consumidos / generados por el LLM",
    labelnames=["model", "operation", "direction"],  # direction: input|output
)


# ============================================================================
# EMBUDO
# ============================================================================

embudo_transitions = Counter(
    "upla_embudo_stage_transitions_total",
    "Transiciones entre etapas del embudo de admision",
    labelnames=["from_stage", "to_stage"],
)


# ============================================================================
# HELPERS DE TIMING (context managers)
# ============================================================================


@contextmanager
def time_agent(agent: str) -> Iterator[None]:
    """Mide la duracion de un bloque y lo registra como upla_agent_duration."""
    t0 = perf_counter()
    try:
        yield
    finally:
        agent_duration.labels(agent=agent).observe(perf_counter() - t0)


@contextmanager
def time_rag(source_type: str = "all") -> Iterator[None]:
    t0 = perf_counter()
    try:
        yield
    finally:
        rag_duration.labels(source_type=source_type).observe(perf_counter() - t0)


@contextmanager
def time_llm(model: str, operation: str = "generate") -> Iterator[None]:
    t0 = perf_counter()
    try:
        yield
    finally:
        llm_duration.labels(model=model, operation=operation).observe(perf_counter() - t0)
