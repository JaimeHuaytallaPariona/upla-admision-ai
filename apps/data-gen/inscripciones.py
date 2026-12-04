"""Generador de inscripciones sinteticas — flujos completos con estados."""
from __future__ import annotations

import argparse
import json
import random
import string
from datetime import datetime, timedelta
from pathlib import Path


def _code(year: int, rng: random.Random) -> str:
    suffix = "".join(rng.choices(string.ascii_uppercase + string.digits, k=6))
    return f"UPLA-{year}-{suffix}"


def generate(postulantes_path: Path, pct_inscritos: float, seed: int) -> list[dict]:
    rng = random.Random(seed)
    inscripciones: list[dict] = []

    # Cargar postulantes
    postulantes = []
    with postulantes_path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                postulantes.append(json.loads(line))

    # Solo un porcentaje de los postulantes efectivamente se inscribe
    n_inscritos = int(len(postulantes) * pct_inscritos)
    inscritos = rng.sample(postulantes, n_inscritos)

    # Estados posibles y sus pesos
    estados = [
        ("REGISTRADO", 0.70),
        ("REGISTRADO_CON_OBSERVACION", 0.15),   # Documentacion incompleta
        ("REGISTRADO_SIN_PAGO", 0.08),
        ("ABANDONADO", 0.05),
        ("ANULADO", 0.02),
    ]
    estado_keys = [k for k, _ in estados]
    estado_weights = [w for _, w in estados]

    base_date = datetime(2026, 10, 1)
    for p in inscritos:
        dias_desde_base = rng.randint(0, 60)
        hora = rng.randint(7, 20)
        minuto = rng.randint(0, 59)
        fecha = base_date + timedelta(days=dias_desde_base, hours=hora, minutes=minuto)
        estado = rng.choices(estado_keys, weights=estado_weights)[0]

        tiempo_atencion = rng.gauss(mu=18, sigma=5)
        tiempo_atencion = max(3, min(45, tiempo_atencion))

        inscripciones.append({
            "codigo_inscripcion": _code(2026, rng),
            "dni": p["dni"],
            "nombres": p["nombres"],
            "apellidos": f"{p['apellido_paterno']} {p['apellido_materno']}",
            "modalidad_key": p["modalidad_key"],
            "canal_key": p["canal_key"],
            "carrera": p["carrera"],
            "fecha_registro": fecha.isoformat(),
            "estado": estado,
            "tiempo_atencion_min": round(tiempo_atencion, 1),
            "canal_entrada": rng.choices(["web", "whatsapp", "presencial"], weights=[0.55, 0.25, 0.20])[0],
            "observaciones": ["documento_pdf_ilegible"] if estado == "REGISTRADO_CON_OBSERVACION" else [],
            "_synthetic": True,
        })
    return inscripciones


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera inscripciones sinteticas")
    parser.add_argument("--postulantes", type=Path,
                        default=Path(__file__).parent / "output" / "postulantes.jsonl")
    parser.add_argument("--pct-inscritos", type=float, default=0.65,
                        help="Porcentaje de postulantes que llegan a inscribirse")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path,
                        default=Path(__file__).parent / "output" / "inscripciones.jsonl")
    args = parser.parse_args()

    if not args.postulantes.exists():
        raise SystemExit(f"Falta {args.postulantes}. Correr primero `postulantes.py`.")

    rows = generate(args.postulantes, args.pct_inscritos, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"OK: {len(rows)} inscripciones -> {args.out}")


if __name__ == "__main__":
    main()
