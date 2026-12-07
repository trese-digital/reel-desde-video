"""Afina una toma: recorre un rango del video en pasos de 0.5 s y mide, para cada ventana candidata,
nitidez media, nitidez p10 (los peores cuadros), sacudida y movimiento. Marca la mejor.

Uso: python afinar_toma.py <video> <desde_s> <hasta_s> [--dur 2.0]
  desde_s..hasta_s = rango donde puede EMPEZAR la ventana; --dur = duración de cada ventana.
"""
import argparse
import sys

import numpy as np

from _comun import error, exigir_herramientas, metricas_video, puntaje_ventana

PASO = 0.5


def main():
    ap = argparse.ArgumentParser(description="Tabla de ventanas candidatas dentro de un rango de un video.")
    ap.add_argument("video")
    ap.add_argument("desde_s", type=float)
    ap.add_argument("hasta_s", type=float)
    ap.add_argument("--dur", type=float, default=2.0, help="duración de la ventana en segundos (2.0)")
    a = ap.parse_args()
    exigir_herramientas("ffmpeg", "ffprobe")
    if a.hasta_s < a.desde_s:
        error("hasta_s debe ser mayor o igual que desde_s")

    filas = metricas_video(a.video, t0=a.desde_s, dur=(a.hasta_s - a.desde_s) + a.dur)
    win = round(a.dur * 30)
    if len(filas) < win:
        error("el rango es más corto que la ventana (o el video termina antes)")
    sh = np.array([r["sharp"] for r in filas])
    sh = sh / (np.percentile(sh, 90) or 1.0)
    mo = np.array([r["motion"] for r in filas])
    je = np.array([r["jerk"] for r in filas])
    me = np.array([r["mean"] for r in filas])
    hi = np.array([r["clip_hi"] for r in filas])
    horiz = bool(filas[0]["horiz"])

    res, t = [], a.desde_s
    while t <= a.hasta_s + 1e-6:
        s = round((t - a.desde_s) * 30)
        if s + win > len(filas):
            break
        sl = slice(s, s + win)
        res.append((t, puntaje_ventana(sh[sl], je[sl], mo[sl], me[sl], hi[sl], horiz),
                    sh[sl].mean(), np.percentile(sh[sl], 10), je[sl].mean(), mo[sl].mean()))
        t += PASO
    mejor = max(res, key=lambda r: r[1])
    print(f"{a.video}  rango {a.desde_s:.1f}-{a.hasta_s:.1f}s  ventana {a.dur:.1f}s  (nitidez relativa al p90 del rango)")
    print("inicio   puntaje  nitidez   p10   sacudida  movimiento")
    for r in res:
        marca = "  <-- mejor" if r is mejor else ""
        print(f"{r[0]:6.1f}s  {r[1]:7.2f}  {r[2]:7.2f}  {r[3]:5.2f}  {r[4]:8.2f}  {r[5]:9.2f}{marca}")
    print(f"\nMejor inicio: {mejor[0]:.1f} s")


if __name__ == "__main__":
    try:
        main()
        sys.stdout.flush()
    except BrokenPipeError:  # p. ej. salida cortada con `| head`: no es un fallo
        pass
    sys.exit(0)  # el resultado ya se imprimió; que una cadena con `&&` no se rompa
