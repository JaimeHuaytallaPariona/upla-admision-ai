"""Ejecuta todos los generadores en orden."""
from __future__ import annotations

import argparse
import subprocess
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass
from pathlib import Path

HERE = Path(__file__).parent


def _run(script: str, args: list[str]) -> None:
    cmd = [sys.executable, str(HERE / script)] + args
    print(f"$ {' '.join(cmd)}")
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        raise SystemExit(f"Fallo: {script}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera todos los datasets sinteticos")
    parser.add_argument("--n-postulantes", type=int, default=5000)
    parser.add_argument("--pct-inscritos", type=float, default=0.65)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    out = HERE / "output"
    out.mkdir(parents=True, exist_ok=True)

    _run("postulantes.py", [
        "--n", str(args.n_postulantes),
        "--seed", str(args.seed),
        "--out", str(out / "postulantes.jsonl"),
    ])
    _run("inscripciones.py", [
        "--postulantes", str(out / "postulantes.jsonl"),
        "--pct-inscritos", str(args.pct_inscritos),
        "--seed", str(args.seed),
        "--out", str(out / "inscripciones.jsonl"),
    ])
    _run("pagos.py", [
        "--inscripciones", str(out / "inscripciones.jsonl"),
        "--seed", str(args.seed),
        "--out", str(out / "pagos.jsonl"),
    ])
    _run("resultados.py", [
        "--inscripciones", str(out / "inscripciones.jsonl"),
        "--seed", str(args.seed),
        "--out", str(out / "resultados.jsonl"),
    ])
    print("\n✓ Todos los datasets sinteticos generados en:", out)


if __name__ == "__main__":
    main()
