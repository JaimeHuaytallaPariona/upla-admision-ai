"""Generador de postulantes sinteticos plausibles para UPLA Junin."""
from __future__ import annotations

import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path

from _fixtures import (
    APELLIDOS_MATERNOS,
    APELLIDOS_PATERNOS,
    CANALES,
    COLEGIOS_JUNIN,
    DNI_MAX,
    DNI_MIN,
    EMAIL_DOMAIN,
    MODALIDADES,
    NOMBRES_FEMENINOS,
    NOMBRES_MASCULINOS,
    TEL_PREFIX,
    UBIGEOS_JUNIN,
)


def _random_fecha_nacimiento(modalidad_key: str, rng: random.Random) -> str:
    """Fecha plausible segun modalidad (los de Mayores30 son >=30, el resto 16-27)."""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass
    today = date.today()
    if modalidad_key == "09-MAYORES-30":
        age = rng.randint(30, 50)
    elif modalidad_key in ("02-SEGUNDA-CARRERA", "03-TRASLADO-EXTERNO"):
        age = rng.randint(20, 35)
    else:
        age = rng.randint(16, 25)
    # Fecha aleatoria dentro del rango del year correspondiente
    birth = today - timedelta(days=age * 365 + rng.randint(0, 364))
    return birth.strftime("%d/%m/%Y")


def _pick_modalidad(rng: random.Random) -> tuple[str, str]:
    r = rng.random()
    cumulative = 0.0
    for key, name, weight in MODALIDADES:
        cumulative += weight
        if r <= cumulative:
            return key, name
    return MODALIDADES[0][0], MODALIDADES[0][1]


def _pick_canal_y_carrera(rng: random.Random) -> tuple[str, str, str]:
    # Distribucion aproximada basada en demanda tipica
    weights = {"I": 0.20, "II": 0.25, "III": 0.25, "IV": 0.15, "V": 0.15}
    canal_key = rng.choices(list(weights.keys()), weights=list(weights.values()))[0]
    canal = CANALES[canal_key]
    carrera = rng.choice(canal["carreras"])
    return canal_key, canal["nombre"], carrera


def generate(n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    used_dnis: set[int] = set()
    rows: list[dict] = []

    for _ in range(n):
        # DNI unico en rango seguro
        while True:
            dni_int = rng.randint(DNI_MIN, DNI_MAX)
            if dni_int not in used_dnis:
                used_dnis.add(dni_int)
                break

        sexo = rng.choice(["MASCULINO", "FEMENINO"])
        if sexo == "MASCULINO":
            nombres = f"{rng.choice(NOMBRES_MASCULINOS)} {rng.choice(NOMBRES_MASCULINOS)}"
        else:
            nombres = f"{rng.choice(NOMBRES_FEMENINOS)} {rng.choice(NOMBRES_FEMENINOS)}"

        apellido_p = rng.choice(APELLIDOS_PATERNOS)
        apellido_m = rng.choice(APELLIDOS_MATERNOS)

        modalidad_key, modalidad_name = _pick_modalidad(rng)
        canal_key, canal_name, carrera = _pick_canal_y_carrera(rng)

        ubigeo_cod, distrito, provincia = rng.choice(UBIGEOS_JUNIN)
        colegio_nombre, colegio_tipo = rng.choice(COLEGIOS_JUNIN)

        telefono = TEL_PREFIX + str(rng.randint(100, 999))
        email_user = f"{nombres.split()[0].lower()}.{apellido_p.lower()}{rng.randint(10, 999)}"
        email = f"{email_user}@{EMAIL_DOMAIN}"

        rows.append({
            "dni": str(dni_int),
            "nombres": nombres,
            "apellido_paterno": apellido_p,
            "apellido_materno": apellido_m,
            "fecha_nacimiento": _random_fecha_nacimiento(modalidad_key, rng),
            "sexo": sexo,
            "nacionalidad": "PERUANA",
            "estado_civil": "SOLTERO(A)",
            "ubigeo_nacimiento": ubigeo_cod,
            "distrito": distrito,
            "provincia": provincia,
            "departamento": "JUNIN",
            "telefono": telefono,
            "email": email,
            "domicilio": f"Jr. {rng.choice(['Los Olivos', 'Las Flores', 'Real', 'Bolivar', 'Ferrocarril', 'Huancavelica', 'Puno', 'Ayacucho'])} {rng.randint(100, 999)}",
            "colegio": colegio_nombre,
            "colegio_tipo": colegio_tipo,
            "pension_mensual": rng.choice([0.0, 150.0, 300.0, 500.0, 800.0]) if colegio_tipo == "PRIVADO" else 0.0,
            "modalidad_key": modalidad_key,
            "modalidad_nombre": modalidad_name,
            "canal_key": canal_key,
            "canal_nombre": canal_name,
            "carrera": carrera,
            "grupo_indigena": rng.choices(["NO", "SI"], weights=[0.92, 0.08])[0],
            "habla_lengua_nativa": rng.choices(["NO", "SI"], weights=[0.85, 0.15])[0],
            "_synthetic": True,
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera postulantes sinteticos")
    parser.add_argument("--n", type=int, default=5000, help="Cantidad de postulantes")
    parser.add_argument("--seed", type=int, default=42, help="Semilla reproducible")
    parser.add_argument("--out", type=Path,
                        default=Path(__file__).parent / "output" / "postulantes.jsonl")
    args = parser.parse_args()

    rows = generate(args.n, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"OK: {len(rows)} postulantes -> {args.out}")


if __name__ == "__main__":
    main()
