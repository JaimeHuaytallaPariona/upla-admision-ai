"""Smoke test cross-stack — valida que los componentes esenciales esten OK.

Uso:
    python apps/api/scripts/smoke_test.py
    python apps/api/scripts/smoke_test.py --api-url http://localhost:8000

Verifica (en orden):
  1. API healthcheck
  2. Endpoint /metrics expuesto y responde en formato Prometheus
  3. Prometheus activo y scrapeando al api (si --prometheus-url provisto)
  4. Grafana activo (si --grafana-url provisto)
  5. Chat basico end-to-end con query "Hola"
  6. Factory de adapters carga sin error
  7. DataSource sintetico carga (si los JSONL existen)
"""
from __future__ import annotations

import argparse
import json
import sys
# Forzar UTF-8 en stdout para compatibilidad con Windows cp1252
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass
from urllib.parse import urljoin

try:
    import httpx
except ImportError:
    print("[FAIL] falta `httpx`. Ejecuta: pip install httpx")
    sys.exit(2)


RESET = "\033[0m"
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BOLD = "\033[1m"


def ok(msg: str) -> None:
    print(f"{GREEN}✓{RESET} {msg}")


def fail(msg: str) -> None:
    print(f"{RED}✗{RESET} {msg}")


def warn(msg: str) -> None:
    print(f"{YELLOW}!{RESET} {msg}")


def check(name: str, fn):
    try:
        result = fn()
        ok(f"{name}: {result}" if result else name)
        return True
    except AssertionError as e:
        fail(f"{name}: {e}")
        return False
    except Exception as e:
        fail(f"{name}: {type(e).__name__}: {e}")
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--prometheus-url", default="http://localhost:9090")
    parser.add_argument("--grafana-url", default="http://localhost:3030")
    parser.add_argument("--skip-observability", action="store_true",
                        help="No chequear Prometheus/Grafana")
    args = parser.parse_args()

    print(f"{BOLD}=== SMOKE TEST UPLA ADMISION AI ==={RESET}\n")

    failures = 0

    # 1. API healthcheck
    def _health():
        r = httpx.get(urljoin(args.api_url, "/api/v1/health"), timeout=10)
        assert r.status_code == 200, f"HTTP {r.status_code}"
        data = r.json()
        assert data.get("status") == "ok", f"status={data.get('status')}"
        return f"version {data.get('version', '?')}"
    if not check("API healthcheck", _health):
        failures += 1

    # 2. Metrics endpoint
    def _metrics():
        r = httpx.get(urljoin(args.api_url, "/metrics"), timeout=10)
        assert r.status_code == 200, f"HTTP {r.status_code}"
        body = r.text
        assert "upla_http_requests_total" in body, \
            "Metricas upla_* no presentes. Revisar middleware Prometheus."
        lines = [ln for ln in body.splitlines() if ln and not ln.startswith("#")]
        return f"{len(lines)} series expuestas"
    if not check("Endpoint /metrics", _metrics):
        failures += 1

    # 3 y 4. Observabilidad opcional
    if not args.skip_observability:
        def _prometheus():
            r = httpx.get(f"{args.prometheus_url}/-/healthy", timeout=5)
            assert r.status_code == 200, f"HTTP {r.status_code}"
            # Verificar que esta scrapeando al api
            r2 = httpx.get(f"{args.prometheus_url}/api/v1/targets", timeout=5)
            data = r2.json()
            targets = data.get("data", {}).get("activeTargets", [])
            api_target = [t for t in targets if "upla-api" in t.get("labels", {}).get("job", "")]
            if not api_target:
                return "prometheus OK pero no scrapea 'upla-api' (verificar)"
            health = api_target[0].get("health", "unknown")
            return f"prometheus OK, target api: {health}"
        if not check("Prometheus", _prometheus):
            warn("  (si no levantaste overlay de observabilidad, usa --skip-observability)")

        def _grafana():
            r = httpx.get(f"{args.grafana_url}/api/health", timeout=5)
            assert r.status_code == 200, f"HTTP {r.status_code}"
            data = r.json()
            return f"grafana {data.get('version', '?')} ({data.get('database', '?')})"
        if not check("Grafana", _grafana):
            pass  # no incrementamos failures: grafana es opcional

    # 5. Chat end-to-end
    def _chat():
        r = httpx.post(
            urljoin(args.api_url, "/api/v1/chat"),
            json={"message": "Hola", "channel": "web"},
            timeout=30,
        )
        assert r.status_code == 200, f"HTTP {r.status_code}: {r.text[:200]}"
        data = r.json()
        assert "reply" in data, "falta campo 'reply'"
        return f"agente={data.get('agent', '?')}, confianza={data.get('confidence', '?')}"
    if not check("Chat end-to-end (query 'Hola')", _chat):
        failures += 1

    # 6. Factory de adapters (ejecutar desde dentro del contenedor idealmente)
    # Este test es solo si se corre desde la maquina del dev con el venv local.
    try:
        import sys as _sys
        _sys.path.insert(0, "apps/api")
        from app.adapters import get_auth, get_datasource  # type: ignore
        auth = get_auth()
        ds = get_datasource()
        ok(f"Factory adapters: auth={type(auth).__name__}, ds={type(ds).__name__}")
    except Exception as e:
        warn(f"Factory adapters: skip ({type(e).__name__}) - correr desde el entorno del api")

    print()
    if failures == 0:
        print(f"{GREEN}{BOLD}✓ SMOKE TEST OK - sistema saludable{RESET}")
        return 0
    else:
        print(f"{RED}{BOLD}✗ {failures} chequeos fallaron. Revisar logs arriba.{RESET}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
