"""Análisis cuadro por cuadro (30 fps, resolución nativa) de todos los videos de una carpeta.

Métricas por cuadro: nitidez (varianza del Laplaciano en la zona central), movimiento de cámara
(correlación de fase), sacudida (cambio de movimiento) y exposición (media, % quemado, % negro).
Luego puntúa ventanas (por defecto de 1.5 s): premia nitidez media y mínima; castiga sacudida,
movimiento, poca luz y quemados. Los videos horizontales se castigan porque al recortarlos a 9:16
pierden ~45 % de resolución.

Salida en <carpeta_salida>: cuadros.csv y ventanas.csv. Los videos se identifican por NOMBRE de archivo.

Uso: python analizar_cuadros.py <carpeta_videos> <carpeta_salida> [--ventana 1.5] [--top 40]
"""
import argparse
import csv
from pathlib import Path

import numpy as np

from _comun import dimensiones, exigir_herramientas, lado_efectivo, listar_videos, metricas_video, puntaje_ventana


def main():
    ap = argparse.ArgumentParser(description="Mide nitidez, sacudida y exposición de cada cuadro y rankea ventanas.")
    ap.add_argument("carpeta_videos")
    ap.add_argument("carpeta_salida")
    ap.add_argument("--ventana", type=float, default=1.5, help="duración de la ventana en segundos (1.5)")
    ap.add_argument("--top", type=int, default=40, help="cuántas ventanas imprimir (40)")
    a = ap.parse_args()
    exigir_herramientas("ffmpeg", "ffprobe")

    salida = Path(a.carpeta_salida)
    salida.mkdir(parents=True, exist_ok=True)
    win = max(2, round(a.ventana * 30))
    por_video = {}
    avisos = []
    for f in listar_videos(a.carpeta_videos):
        w, h = dimensiones(f)
        ef = lado_efectivo(w, h)
        if w > h:
            avisos.append(f"{f.name}: horizontal {w}x{h}; al recortar a 9:16 quedan {ef}x{h} px (ancho efectivo {ef} px)")
        elif ef < 720:
            avisos.append(f"{f.name}: resolución baja {w}x{h}; se ampliará a 1080 de ancho (ancho efectivo {ef} px)")
        filas = metricas_video(f)
        for r in filas:
            r["video"] = f.name
        por_video[f.name] = filas
        print(f"{f.name}: {len(filas)} cuadros", "(horizontal)" if filas and filas[0]["horiz"] else "(vertical)", flush=True)

    bajos = [x for x in avisos if "resolución baja" in x or int(x.split("ancho efectivo ")[1].split(" ")[0]) < 720]
    if bajos:
        print("\nAVISOS DE RESOLUCIÓN (lado corto efectivo < 720 px: se verá suave en pantalla completa):")
        for x in avisos:
            print("  - " + x)
        print("  Úsalos solo en planos cortos y cerrados, o pide los originales del celular.")
    todas = [r for fs in por_video.values() for r in fs]
    if not todas:
        raise SystemExit("ERROR: no se pudo leer ningún cuadro")
    campos = ["video", "frame", "t", "horiz", "sharp", "motion", "jerk", "mean", "clip_hi", "clip_lo"]
    with open(salida / "cuadros.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=campos)
        wr.writeheader()
        wr.writerows(todas)

    ref = np.percentile([r["sharp"] for r in todas], 90) or 1.0
    ventanas = []
    for nombre, rs in por_video.items():
        sh = np.array([r["sharp"] for r in rs]) / ref
        mo = np.array([r["motion"] for r in rs])
        je = np.array([r["jerk"] for r in rs])
        me = np.array([r["mean"] for r in rs])
        hi = np.array([r["clip_hi"] for r in rs])
        horiz = bool(rs[0]["horiz"])
        for s in range(0, len(rs) - win, 3):
            sl = slice(s, s + win)
            sc = puntaje_ventana(sh[sl], je[sl], mo[sl], me[sl], hi[sl], horiz)
            ventanas.append((sc, nombre, s, sh[sl].mean(), np.percentile(sh[sl], 10), je[sl].mean(), mo[sl].mean(), me[sl].mean()))
    ventanas.sort(key=lambda v: v[0], reverse=True)
    # ventanas no traslapadas: separadas al menos 2 ventanas dentro del mismo video
    elegidas = []
    for v in ventanas:
        if all(not (p[1] == v[1] and abs(p[2] - v[2]) < win * 2) for p in elegidas):
            elegidas.append(v)
    with open(salida / "ventanas.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["rank", "score", "video", "t_ini", "nitidez", "nitidez_p10", "sacudida", "mov", "brillo"])
        for i, p in enumerate(elegidas, 1):
            wr.writerow([i, round(p[0], 3), p[1], round(p[2] / 30, 2)] + [round(float(x), 2) for x in p[3:]])

    print(f"\nventanas: {len(elegidas)}  ->  {salida / 'ventanas.csv'}")
    print("rank score  video                                   t_ini  nitidez  p10  sacudida  mov  brillo")
    for i, p in enumerate(elegidas[:a.top], 1):
        print(f"{i:3d}  {p[0]:5.2f}  {p[1][:38]:38s} {p[2]/30:6.1f}s  {p[3]:5.2f}  {p[4]:5.2f}  {p[5]:5.1f}  {p[6]:5.1f}  {p[7]:4.0f}")


if __name__ == "__main__":
    main()
