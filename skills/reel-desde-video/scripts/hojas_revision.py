"""Hojas de revisión a ojo: las mejores ventanas del ranking (y, si se pasa --tomas, las tomas actuales
etiquetadas "ACTUAL n"). Cada ventana muestra 3 cuadros a media resolución nativa (sin escalar hacia
arriba, para que las miniaturas no mientan sobre la nitidez).

Uso: python hojas_revision.py <carpeta_videos> <carpeta_analisis> [--top 33] [--tomas tomas.json]
Salida: <carpeta_analisis>/hoja1.jpg, hoja2.jpg, ...
"""
import argparse
import csv
import subprocess
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

from _comun import Plan, error, exigir_herramientas, fuente, listar_videos

TW, TH = 216, 384
POR_HOJA = 12


def cuadro(archivo, t, cx=0.5):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(archivo), "-frames:v", "1",
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    if not b:
        return Image.new("RGB", (TW, TH), "black")
    im = Image.open(BytesIO(b)).convert("RGB")
    w, h = im.size
    if w > h:
        cw = int(h * 9 / 16)
        x = int(min(max(cx * w - cw / 2, 0), w - cw))
        im = im.crop((x, 0, x + cw, h))
    return im.resize((TW, TH), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser(description="Hojas de contacto para revisar a ojo las mejores ventanas.")
    ap.add_argument("carpeta_videos")
    ap.add_argument("carpeta_analisis")
    ap.add_argument("--top", type=int, default=33)
    ap.add_argument("--tomas", help="tomas.json: agrega las tomas actuales como 'ACTUAL n'")
    a = ap.parse_args()
    exigir_herramientas("ffmpeg")

    carpeta, an = Path(a.carpeta_videos), Path(a.carpeta_analisis)
    csv_v = an / "ventanas.csv"
    if not csv_v.is_file():
        error(f"falta {csv_v}: corre primero analizar_cuadros.py")

    def corto(nombre):
        """Nombre de archivo sin extensión, recortado por la izquierda si es largo (lo distintivo suele ir al final)."""
        s = Path(nombre).stem
        return s if len(s) <= 24 else "…" + s[-23:]

    items = []  # (etiqueta, archivo, t, cx)
    for r in list(csv.DictReader(open(csv_v, encoding="utf-8")))[:a.top]:
        arch = carpeta / r["video"]
        if arch.is_file():
            items.append((f"#{r['rank']} {corto(r['video'])} {float(r['t_ini']):.1f}s", arch, float(r["t_ini"]), 0.5))
    if a.tomas:
        plan = Plan(a.tomas)
        for k, t in enumerate(plan.tomas):
            arch = carpeta / t["video"]
            if not arch.is_file():
                arch = plan.archivo_video(k)
            items.append((f"ACTUAL {k} {corto(arch.name)} {t['inicio']:.1f}s", arch, float(t["inicio"]), float(t.get("cx", 0.5))))

    fnt = fuente(22)
    for s in range(0, len(items), POR_HOJA):
        trozo = items[s:s + POR_HOJA]
        hoja = Image.new("RGB", (4 * (3 * TW + 20), ((len(trozo) + 3) // 4) * (TH + 34)), "black")
        for i, (et, arch, t, cx) in enumerate(trozo):
            x, y = (i % 4) * (3 * TW + 20), (i // 4) * (TH + 34)
            ImageDraw.Draw(hoja).text((x + 4, y + 4), et, font=fnt, fill="yellow")
            for k, dt in enumerate((0.1, 0.75, 1.4)):
                hoja.paste(cuadro(arch, t + dt, cx), (x + k * TW, y + 32))
        out = an / f"hoja{s // POR_HOJA + 1}.jpg"
        hoja.save(out, quality=88)
        print(out)


if __name__ == "__main__":
    main()
