"""Calcula la duración total del reel a partir de tomas.json:
    total = suma de las tomas, o más si alguna capa se extiende después de la última toma
    (p. ej. un cierre de 4 s que arranca 0.5 s antes del final: total = tomas + 3.5 s).

Los cuadros se calculan redondeando los INICIOS acumulados de cada toma (no cada duración por separado), así que
tomas de 0.25 s a 30 fps (7.5 cuadros) se reparten 8/7/8/7... y el reel mide exactamente la suma de sus partes.
Reporta la duración final en cuadros y avisa de tomas de menos de 3 cuadros.

Uso: python duracion.py <tomas.json> [--objetivo 20]
  --objetivo  duración deseada en segundos: dice cuánto falta o sobra y cómo alcanzarla.
"""
import argparse
from fractions import Fraction

from _comun import Plan

MIN_CUADROS = 3


def main():
    ap = argparse.ArgumentParser(description="Duración total del reel según tomas.json.")
    ap.add_argument("tomas")
    ap.add_argument("--objetivo", type=float, help="duración deseada en segundos")
    a = ap.parse_args()

    plan = Plan(a.tomas)
    fps = plan.fps
    exacta = float(sum((Fraction(str(t["dur"])) for t in plan.tomas), Fraction(0)))
    print(f"{len(plan.tomas)} tomas: {plan.dur_tomas:.3f} s = {plan.total_cuadros} cuadros a {fps} fps "
          f"(suma exacta de las duraciones: {exacta:.4f} s)")
    print(f"cuadros por toma: {plan.nf}")
    pocas = [i for i, n in enumerate(plan.nf) if n < MIN_CUADROS]
    if pocas:
        print(f"AVISO: las tomas {pocas} duran menos de {MIN_CUADROS} cuadros ({', '.join(str(plan.nf[i]) for i in pocas)}): "
              "casi no se ven. Alárgalas o quítalas.")
    medios = [i for i, t in enumerate(plan.tomas) if (Fraction(str(t["dur"])) * fps).denominator != 1]
    if medios:
        print(f"nota: {len(medios)} toma(s) no duran un número entero de cuadros a {fps} fps (p. ej. 0.25 s = 7.5): "
              "se reparten entre cuadros vecinos (8/7) para que los cortes sigan en la rejilla.")
    extra = plan.dur_total - plan.dur_tomas
    for c in plan.capas:
        marca = f"  (se extiende {c['fin'] - plan.dur_tomas:.2f} s después de la última toma)" if c["fin"] > plan.dur_tomas else ""
        print(f"  capa {c['id']} [{c['tipo']}]: {c['ini']:.2f} - {c['fin']:.2f} s{marca}")
    print(f"extensión del fondo (última toma congelada): {extra:.2f} s")
    print(f"DURACIÓN TOTAL: {plan.dur_total:.3f} s = {plan.total_cuadros + plan.cuadros_extension} cuadros")
    if a.objetivo is not None:
        falta = a.objetivo - plan.dur_total
        print(f"objetivo {a.objetivo:.1f} s: {'faltan' if falta > 0 else 'sobran'} {abs(falta):.2f} s")
        n = falta / 1.75
        if abs(n) >= 0.5:
            print(f"  opción: {'agregar' if n > 0 else 'quitar'} ~{abs(n):.0f} toma(s) de 1.5-2 s")
        if extra > 0:
            print(f"  opción: alargar/acortar lo que se extiende después de la última toma (hoy {extra:.2f} s -> {extra + falta:.2f} s)")


if __name__ == "__main__":
    main()
