#!/usr/bin/env python3
"""Valida el piloto y genera un plan JSON; no genera ni finge un video."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def cargar(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def validar(personajes, escena):
    errores = []
    ids = set(personajes.get("personajes", {}))
    usados = set(escena.get("personajes", []))
    for personaje in sorted(usados - ids):
        errores.append(f"Personaje sin ficha visual: {personaje}")
    planos = escena.get("escenas", [])
    if not planos:
        errores.append("El piloto no contiene planos.")
    numeros = [p.get("plano") for p in planos]
    if len(numeros) != len(set(numeros)):
        errores.append("Hay números de plano repetidos.")
    duracion = 0.0
    for p in planos:
        d = p.get("duracion_segundos", 0)
        if not isinstance(d, (int, float)) or d <= 0:
            errores.append(f"Duración inválida en plano {p.get('plano')}.")
        else:
            duracion += d
        dialogo = p.get("dialogo", {})
        if dialogo.get("personaje") not in ids:
            errores.append(f"El diálogo del plano {p.get('plano')} no tiene personaje válido.")
        if not str(dialogo.get("texto", "")).strip():
            errores.append(f"Falta diálogo en plano {p.get('plano')}.")
        if not p.get("accion") or not p.get("actuacion"):
            errores.append(f"Falta acción o actuación en plano {p.get('plano')}.")
    objetivo = escena.get("duracion_objetivo_segundos", 0)
    if objetivo and abs(duracion - objetivo) > 0.01:
        errores.append(f"Los planos suman {duracion:g}s, pero el objetivo indica {objetivo:g}s.")
    return errores, duracion


def construir_plan(personajes, escena, duracion):
    return {
        "proyecto": "DramaShorts",
        "serie": escena["serie"],
        "titulo": escena["titulo"],
        "estado": "preparado_para_motor_real",
        "video_generado": False,
        "duracion_total_segundos": duracion,
        "formato": escena.get("formato", "9:16"),
        "personajes": [
            {"id": pid, "nombre": personajes["personajes"][pid]["nombre"],
             "rasgos_fijos": personajes["personajes"][pid]["rasgos_fijos"],
             "vestuario": personajes["personajes"][pid].get("vestuario_piloto", [])}
            for pid in escena.get("personajes", [])
        ],
        "planos": escena["escenas"]
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--personajes", type=Path, default=ROOT / "personajes/biblia_visual.json")
    parser.add_argument("--escena", type=Path, default=ROOT / "piloto/escena_lina_marco.json")
    parser.add_argument("--salida", type=Path, default=ROOT / "salida_piloto/plan_animacion.json")
    args = parser.parse_args()
    personajes, escena = cargar(args.personajes), cargar(args.escena)
    errores, duracion = validar(personajes, escena)
    if errores:
        for error in errores:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    plan = construir_plan(personajes, escena, duracion)
    args.salida.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(f"OK: {len(plan['planos'])} planos, {duracion:g}s, {len(plan['personajes'])} personajes.")
    print(f"Plan listo: {args.salida}")
    print("NOTA: esto valida y prepara la producción; todavía no genera un MP4 animado.")

if __name__ == "__main__":
    main()
