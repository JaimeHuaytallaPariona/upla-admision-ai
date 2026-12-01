# Patch a `apps/api/app/main.py` — Día 1

Dos cambios puntuales. NO reemplazar el archivo completo; agregar solo lo
siguiente.

## 1. Imports (al inicio del archivo, junto a los otros imports)

```python
from app.observability import PrometheusMiddleware, mount_metrics_endpoint
```

## 2. Registro del middleware y endpoint (justo después de `app = FastAPI(...)`)

Buscar en `main.py` la línea donde se crea la app, algo como:

```python
app = FastAPI(
    title="UPLA Admisión AI",
    version="0.1.0",   # <-- bump a "0.3.0-dev"
    ...
)
```

**Bumpear la versión** a `"0.3.0-dev"`. Y justo abajo, antes de los `include_router(...)`:

```python
# === Observabilidad (Eje 6) ===
app.add_middleware(PrometheusMiddleware)
mount_metrics_endpoint(app)   # expone GET /metrics
```

## 3. Validación (post-patch)

```bash
# Dentro del contenedor API
docker compose exec api python -c "
from app.observability import PrometheusMiddleware, mount_metrics_endpoint
from app.adapters import get_auth, get_datasource
print('✓ Imports OK')
auth = get_auth()
ds = get_datasource()
print(f'✓ Adapters: auth={type(auth).__name__}, ds={type(ds).__name__}')
"
```

Debe imprimir sin errores.
