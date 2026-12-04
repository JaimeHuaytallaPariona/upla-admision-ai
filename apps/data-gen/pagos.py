"""Generador de pagos sinteticos — transacciones bancarias con N. operacion."""
from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

from _fixtures import BANCOS, MONTO_BY_MODALIDAD


def generate(inscripciones_path: Path, seed: int) -> list[dict]:
    rng = random.Random(seed)
    pagos: list[dict] = []

    with inscripciones_path.open("r", encoding="utf-8") as f:
        inscripciones = [json.loads(ln) for ln in f if ln.strip()]

    for ins in inscripciones:
        # Las inscripciones SIN_PAGO no generan transaccion
        if ins["estado"] in ("REGISTRADO_SIN_PAGO", "ABANDONADO", "ANULADO"):
            continue

        banco_code, banco_name = rng.choice(BANCOS)
        op_num = f"{banco_code}-{rng.randint(0, 9999999):07d}"
        monto = MONTO_BY_MODALIDAD.get(ins["modalidad_key"], 150)

        # Pago usualmente 0-3 dias ANTES de la inscripcion
        fecha_ins = datetime.fromisoformat(ins["fecha_registro"])
        fecha_pago = fecha_ins - timedelta(
            days=rng.randint(0, 3),
            hours=rng.randint(0, 20),
            minutes=rng.randint(0, 59),
        )
        pagos.append({
            "operation_number": op_num,
            "banco": banco_name,
            "banco_codigo": banco_code,
            "dni": ins["dni"],
            "codigo_inscripcion": ins["codigo_inscripcion"],
            "monto": monto,
            "currency": "PEN",
            "fecha_pago": fecha_pago.isoformat(),
            "concepto": f"ADMISION {ins['canal_key']} - {ins['modalidad_key']}",
            "estado": "CONCILIADO" if rng.random() > 0.05 else "PENDIENTE",
            "_synthetic": True,
        })
    return pagos


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera pagos sinteticos")
    parser.add_argument("--inscripciones", type=Path,
                        default=Path(__file__).parent / "output" / "inscripciones.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path,
                        default=Path(__file__).parent / "output" / "pagos.jsonl")
    args = parser.parse_args()

    if not args.inscripciones.exists():
        raise SystemExit(f"Falta {args.inscripciones}. Correr primero `inscripciones.py`.")

    rows = generate(args.inscripciones, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"OK: {len(rows)} pagos -> {args.out}")


if __name__ == "__main__":
    main()
