"""Observabilidad — instrumentacion Prometheus para los 7 agentes."""
from app.observability.metrics import (
    agent_duration,
    agent_invocations,
    embudo_transitions,
    handoff_total,
    http_duration,
    http_requests,
    intent_classifications,
    llm_duration,
    llm_tokens,
    rag_chunks,
    rag_duration,
    time_agent,
    time_llm,
    time_rag,
)
from app.observability.middleware import PrometheusMiddleware, mount_metrics_endpoint

from app.observability.audit import audit
from app.observability.pii_filter import install_pii_filter, scrub

__all__ = [
    # Metrics
    "http_requests", "http_duration",
    "agent_invocations", "agent_duration",
    "rag_duration", "rag_chunks",
    "llm_duration", "llm_tokens",
    "handoff_total", "intent_classifications",
    "embudo_transitions",
    # Context managers / helpers
    "time_agent", "time_rag", "time_llm",
    # Middleware
    "PrometheusMiddleware", "mount_metrics_endpoint",
    # PII + audit
    "audit", "install_pii_filter", "scrub",
]
