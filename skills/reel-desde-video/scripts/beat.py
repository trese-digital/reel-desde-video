"""Mide el BPM, la fase y los beats de la música del usuario, y sugiere duraciones de toma alineadas a la rejilla.

Entrega: BPM, confianza (0-1), fase (el primer beat, en segundos) y la lista de tiempos de beat; en un resumen
legible o en JSON. Con --cortes N --cada K sugiere N tomas de K beats cada una, con los cortes sobre los beats
y las duraciones ya en cuadros exactos (se pueden pegar en `dur` de tomas.json).

Uso: python beat.py <audio> [--cortes N --cada K] [--fps 30] [--json] [--salida beat.json]
  --cortes N   número de tomas a sugerir
  --cada K     beats por toma (por omisión 1; 0.5 = medio beat); la primera toma arranca en 0 y termina en el
               beat número K (si la fase es > 0 queda más larga); las demás miden K beats
  --json       imprime solo el JSON (en lugar del resumen)
  --salida     además guarda el JSON en ese archivo
"""
import argparse
import json
import sys
from pathlib import Path

from _audio import analizar_pulso, leer_audio, tiempos_beat
from _comun import cuadro_de, duracion, error, exigir_herramientas

MIN_CUADROS = 3


def sugerir_tomas(fase, periodo, cortes, cada, fps):
    """Cortes sobre la rejilla de beats: el corte j cae en fase + j*cada*periodo. Cuadros enteros por inicios
    acumulados (sin acumular error de redondeo)."""
    from fractions import Fraction
    corte_s = [Fraction(str(fase)) + j * Fraction(str(cada)) * Fraction(str(periodo)) for j in range(1, cortes + 1)]
    marcas = [0] + [cuadro_de(c, fps) for c in corte_s]
    cuadros = [b - a for a, b in zip(marcas[:-1], marcas[1:])]
    return {"cortes": cortes, "cada_beats": cada, "fps": fps,
            "cortes_s": [round(m / fps, 4) for m in marcas[1:]],
            "cuadros": cuadros, "duraciones": [round(n / fps, 5) for n in cuadros],
            "pocos_cuadros": [i for i, n in enumerate(cuadros) if n < MIN_CUADROS]}


def main():
    ap = argparse.ArgumentParser(description="BPM, fase y beats de una pista de audio; sugiere duraciones de toma al beat.")
    ap.add_argument("audio")
    ap.add_argument("--cortes", type=int, help="número de tomas a sugerir")
    ap.add_argument("--cada", type=float, help="beats por toma (1 = un beat; 0.5 = medio beat)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--json", action="store_true", help="imprime solo el JSON")
    ap.add_argument("--salida", help="guarda el JSON en este archivo")
    a = ap.parse_args()
    exigir_herramientas("ffmpeg", "ffprobe")
    if not Path(a.audio).is_file():
        error(f"no existe el audio '{a.audio}'")
    if a.cada is not None and a.cortes is None:
        error("--cada necesita --cortes N (cuántas tomas sugerir)")
    if (a.cortes is not None and a.cortes < 1) or (a.cada is not None and a.cada <= 0):
        error("--cortes debe ser >= 1 y --cada > 0")

    x, sr = leer_audio(a.audio)
    dur = duracion(a.audio) or len(x) / sr
    pulso = analizar_pulso(x, sr)
    if not pulso.get("bpm"):
        error(f"no pude medir el pulso: {pulso.get('nota')}")
    res = {"archivo": Path(a.audio).name, "duracion": round(dur, 3), **pulso,
           "beats": tiempos_beat(pulso["fase"], pulso["periodo"], dur)}
    if a.cortes:
        res["sugerencia"] = sugerir_tomas(pulso["fase"], pulso["periodo"], a.cortes, a.cada or 1.0, a.fps)
    texto = json.dumps(res, ensure_ascii=False, indent=2)
    if a.salida:
        Path(a.salida).write_text(texto, encoding="utf-8")

    if a.json:
        sys.stdout.buffer.write((texto + "\n").encode("utf-8"))
        return
    b = res["beats"]
    print(f"{res['archivo']}: {res['duracion']:.2f} s")
    print(f"BPM: {res['bpm']}   confianza: {res['confianza']}   periodo: {res['periodo']} s")
    print(f"Fase (primer beat): {res['fase']:.3f} s")
    print(f"Beats ({len(b)}): " + ", ".join(f"{t:.3f}" for t in b[:10]) + (" ..." if len(b) > 10 else ""))
    if res["confianza"] < 0.15:
        print("AVISO: confianza baja: la música tiene poco pulso marcado; no te fíes del BPM sin escucharla.")
    if "sugerencia" in res:
        s = res["sugerencia"]
        print(f"\nSugerencia: {s['cortes']} tomas de {s['cada_beats']:g} beat(s), cortes sobre el beat a {s['fps']} fps")
        print(f"  dur (pegar en tomas.json): {s['duraciones']}")
        print(f"  cuadros por toma: {s['cuadros']}")
        print(f"  cortes en (s): {s['cortes_s']}")
        if s["pocos_cuadros"]:
            print(f"  AVISO: las tomas {s['pocos_cuadros']} miden menos de {MIN_CUADROS} cuadros: usa --cada mayor.")
        print("  El reel arranca con la música en 0 s. Si el primer beat (fase) no cae donde quieres, "
              "recorta el audio antes de usarlo.")


if __name__ == "__main__":
    main()
