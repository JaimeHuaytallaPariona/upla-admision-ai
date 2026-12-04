# apps/data-gen — Generadores de data sintetica

Modulo para generar datasets sinteticos **plausibles pero sin corresponder a
personas reales**, usados por todos los ejes de v0.3 para pruebas,
desarrollo, dashboards y demos.

## Principios

1. **Reproducible**: todos los generadores aceptan `--seed`
2. **Escalable**: configurable en volumen (`--n 5000`, `--n 50000`)
3. **Plausible**: distribuciones calibradas al ecosistema UPLA Junin
4. **Seguro**:
   - DNIs en rango `99000000`-`99999999` (fuera del rango RENIEC real)
   - Nombres combinados de listas seguras, sin corresponder a personas reales
   - Telefonos con prefijo `999-999` (bloque reservado)
   - Emails con dominio `@test.synthetic.upla.local` (no existe)

## Ejecucion

```bash
# Desde la raiz del repo
pip install -r apps/data-gen/requirements.txt

# Generar todo con defaults (5000 postulantes, seed 42)
python apps/data-gen/generate_all.py

# Custom: volumen + seed
python apps/data-gen/generate_all.py --n-postulantes 10000 --seed 7

# Generar un dataset individual
python apps/data-gen/postulantes.py --n 1000 --out output/postulantes.jsonl
python apps/data-gen/inscripciones.py --n 800 --out output/inscripciones.jsonl
python apps/data-gen/pagos.py --n 1500 --out output/pagos.jsonl
```

## Outputs

Todos los JSONL generados van a `apps/data-gen/output/`:

| Archivo | Contenido |
|---|---|
| `postulantes.jsonl` | 1 postulante por linea: datos demograficos, modalidad, programa, canal |
| `inscripciones.jsonl` | 1 inscripcion por linea: codigo, estado, pagos asociados, tiempos |
| `pagos.jsonl` | 1 transaccion por linea: N. operacion, monto, fecha, banco, concepto |
| `resultados.jsonl` | 1 resultado por linea (solo subset): puntaje, puesto, condicion |
| `interacciones_chat.jsonl` | 1 conversacion por linea: queries, respuestas, agente activado |

## Como se usa en el resto de la app

El `SyntheticDataSource` (en `apps/api/app/adapters/stub/datasource_synthetic.py`)
lee estos JSONL al iniciar el servicio API. Si los archivos no existen, el
DataSource arranca vacio y loguea un warning con la instruccion para generarlos.

Para pasar a produccion: reemplazar el adapter por `UPLACRMAdapter` (contra la
BD real del CRM de admision). Ningun codigo de agentes / endpoints cambia.
