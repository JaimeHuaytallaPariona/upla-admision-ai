"""Generador de resultados sinteticos de examen de admision."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def generate(inscripciones_path: Path, seed: int) -> list[dict]:
    rng = random.Random(seed)
    resultados: list[dict] = []

    with inscripciones_path.open("r", encoding="utf-8") as f:
        inscripciones = [json.loads(ln) for ln in f if ln.strip()]

    # Solo generamos resultados para inscripciones REGISTRADO o REGISTRADO_CON_OBSERVACION
    validos = [i for i in inscripciones if i["estado"].startswith("REGISTRADO")
               and i["estado"] != "REGISTRADO_SIN_PAGO"]

    # Agrupar por carrera para asignar puestos
    by_carrera: dict[str, list[dict]] = {}
    for ins in validos:
        by_carrera.setdefault(ins["carrera"], []).append(ins)

    for carrera, group in by_carrera.items():
        # Puntajes con distribucion normal centrada en 65, sigma 15, truncada [0, 100]
        for ins in group:
            puntaje = max(0, min(100, rng.gauss(mu=65, sigma=15)))
            ins["_puntaje"] = round(puntaje, 1)

        # Ordenar y asignar puesto
        group.sort(key=lambda x: x["_puntaje"], reverse=True)

        # Vacantes aproximadas por carrera (synthetic cap)
        vacantes = max(10, len(group) // 3)

        for puesto, ins in enumerate(group, start=1):
            condicion = "INGRESO" if puesto <= vacantes else "NO INGRESO"
            resultados.append({
                "dni": ins["dni"],
                "nombres_completos": f"{ins['nombres']} {ins['apellidos']}",
                "carrera": ins["carrera"],
                "canal_key": ins["canal_key"],
                "modalidad_key": ins["modalidad_key"],
                "puntaje": ins["_puntaje"],
                "puesto": puesto,
                "vacantes": vacantes,
                "condicion": condicion,
                "proceso": "2027-I",
                "_synthetic": True,
            })
    return resultados


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera resultados sinteticos")
    parser.add_argument("--inscripciones", type=Path,
                        default=Path(__file__).parent / "output" / "inscripciones.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path,
                        default=Path(__file__).parent / "output" / "resultados.jsonl")
    args = parser.parse_args()

    if not args.inscripciones.exists():
        raise SystemExit(f"Falta {args.inscripciones}. Correr primero `inscripciones.py`.")

    rows = generate(args.inscripciones, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"OK: {len(rows)} resultados -> {args.out}")


if __name__ == "__main__":
    main()
