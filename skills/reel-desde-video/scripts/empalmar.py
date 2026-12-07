"""Reemplaza, por índice de cuadro, los segmentos de algunas tomas en un video base ya escalado con los
de un parche (que contiene SOLO esas tomas, en orden ascendente de toma). Sirve para escalar con IA
solo las tomas que cambiaron y no repetir todo.

Uso: python empalmar.py <tomas.json> <base_escalada.mp4> <parche_escalado.mp4> --solo 3,7 <salida.mp4>
Valida: base = todas las tomas; parche = solo las de --solo; salida = mismo total que la base.
"""
import argparse
import tempfile
from pathlib import Path

from _comun import Plan, contar_cuadros, dimensiones, error, exigir_herramientas, ffmpeg


def main():
    ap = argparse.ArgumentParser(description="Reemplaza tomas de la base por las del parche.")
    ap.add_argument("tomas")
    ap.add_argument("base")
    ap.add_argument("parche")
    ap.add_argument("salida")
    ap.add_argument("--solo", required=True, help="índices de toma a reemplazar (base 0), p. ej. 3,7")
    a = ap.parse_intermixed_args()
    exigir_herramientas("ffmpeg", "ffprobe")

    plan = Plan(a.tomas)
    solo = plan.indices(a.solo)
    n_base, n_parche = contar_cuadros(a.base), contar_cuadros(a.parche)
    esp_parche = sum(plan.nf[i] for i in solo)
    if n_base != plan.total_cuadros:
        error(f"la base tiene {n_base} cuadros y tomas.json suma {plan.total_cuadros}")
    if n_parche != esp_parche:
        error(f"el parche tiene {n_parche} cuadros y las tomas {solo} suman {esp_parche}")
    W, H = dimensiones(a.base)
    pw, ph = dimensiones(a.parche)
    escala = "" if (pw, ph) == (W, H) else f"scale={W}:{H}:flags=lanczos,"
    if escala:
        print(f"aviso: el parche mide {pw}x{ph} y la base {W}x{H}; se escala el parche a la base")

    with tempfile.TemporaryDirectory(prefix="empalme_", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        piezas, off = [], 0
        for k in range(len(plan.tomas)):
            n = plan.nf[k]
            if k in solo:
                src, ini, pre = a.parche, off, escala
                off += n
            else:
                src, ini, pre = a.base, plan.inicios[k], ""
            out = tmp / f"p{k:03d}.mp4"
            ffmpeg("-i", src, "-an", "-vf", f"{pre}trim=start_frame={ini}:end_frame={ini + n},setpts=PTS-STARTPTS",
                   "-c:v", "libx264", "-crf", "8", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", plan.fps, out)
            piezas.append(out)
        lista = tmp / "lista.txt"
        lista.write_text("".join(f"file '{p.name}'\n" for p in piezas), encoding="utf-8")
        salida = Path(a.salida)
        salida.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg("-f", "concat", "-safe", "0", "-i", lista, "-c:v", "libx264", "-crf", "10", "-preset", "slow",
               "-pix_fmt", "yuv420p", "-r", plan.fps, salida)
    real = contar_cuadros(salida)
    print(f"{salida}  cuadros: {real} (esperados {plan.total_cuadros})  reemplazadas: {solo}")
    if real != plan.total_cuadros:
        error("el conteo de cuadros del resultado no coincide con tomas.json")


if __name__ == "__main__":
    main()
