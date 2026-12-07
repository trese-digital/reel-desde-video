"""Convierte un logo con fondo blanco (JPG/PNG) en PNG transparente recortado y, si icono y texto
están separados por un hueco vertical, los parte en dos archivos para animarlos por separado.

Genera en <carpeta_assets>: logo.png (siempre), logo-icono.png y logo-texto.png (si encuentra el hueco).
Si el PNG de entrada ya trae transparencia real, la respeta.

Uso: python separar_logo.py <logo.jpg|png> <carpeta_assets>
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

UMBRAL = 8  # alfa máximo que se considera "vacío"


def a_transparente(ruta):
    im = Image.open(ruta)
    if im.mode in ("RGBA", "LA") or "transparency" in im.info:
        rgba = im.convert("RGBA")
        if np.asarray(rgba.getchannel("A")).min() < 250:
            return rgba
    lg = np.asarray(im.convert("RGB")).astype(np.float32)
    alfa = np.clip((255 - lg.min(axis=2)) * 3.0, 0, 255) / 255.0
    # des-mezcla el blanco: color = (pixel - 255*(1-alfa)) / alfa
    rgb = np.where(alfa[..., None] > 0.02, (lg - 255 * (1 - alfa[..., None])) / np.maximum(alfa[..., None], 0.02), 255)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alfa * 255]).astype(np.uint8), "RGBA")


def recortar(im):
    caja = im.getchannel("A").point(lambda v: 255 if v > UMBRAL else 0).getbbox()
    return im.crop(caja) if caja else im


def main():
    ap = argparse.ArgumentParser(description="Logo con fondo blanco -> PNG transparente (+ icono/texto).")
    ap.add_argument("logo")
    ap.add_argument("carpeta_assets")
    a = ap.parse_args()

    destino = Path(a.carpeta_assets)
    destino.mkdir(parents=True, exist_ok=True)
    logo = recortar(a_transparente(a.logo))
    logo.save(destino / "logo.png")
    print(f"logo.png          {logo.width}x{logo.height}")

    # hueco icono/texto: primera columna vacía entre 20 % y 50 % del ancho
    col_max = np.asarray(logo.getchannel("A")).max(axis=0)
    corte = next((x for x in range(int(logo.width * 0.2), int(logo.width * 0.5)) if col_max[x] <= UMBRAL), None)
    if corte is None:
        print("No encontré hueco entre icono y texto: solo se generó logo.png (se animará el logo entero).")
        return
    icono = recortar(logo.crop((0, 0, corte, logo.height)))
    texto = recortar(logo.crop((corte, 0, logo.width, logo.height)))
    icono.save(destino / "logo-icono.png")
    texto.save(destino / "logo-texto.png")
    print(f"logo-icono.png    {icono.width}x{icono.height}  (hueco en x={corte})")
    print(f"logo-texto.png    {texto.width}x{texto.height}")


if __name__ == "__main__":
    main()
