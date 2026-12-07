"""Sube un archivo a la URL prefirmada que devuelve `media_upload` de Higgsfield, con curl.
(La subida directa con Python/requests da 403: hace falta el encabezado If-None-Match: *.)
Imprime el código HTTP y termina con error si no es 200. Nunca imprime la URL (es una credencial).

Uso: python subir_higgsfield.py <archivo> <upload_url> [--tipo video/mp4]
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="PUT de un archivo a una URL prefirmada de Higgsfield.")
    ap.add_argument("archivo")
    ap.add_argument("upload_url")
    ap.add_argument("--tipo", default="video/mp4", help="Content-Type (video/mp4)")
    a = ap.parse_args()

    if not Path(a.archivo).is_file():
        sys.exit(f"ERROR: no existe {a.archivo}")
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if not curl:
        sys.exit("ERROR: no encuentro curl en el PATH")
    r = subprocess.run([curl, "-s", "-o", os.devnull, "-w", "%{http_code}", "-X", "PUT",
                        "-H", f"Content-Type: {a.tipo}", "-H", "If-None-Match: *",
                        "--data-binary", f"@{a.archivo}", a.upload_url], capture_output=True, text=True)
    codigo = r.stdout.strip()
    print(f"HTTP {codigo}")
    if codigo != "200":
        sys.exit("ERROR: la subida no devolvió 200 (¿URL vencida? pide otra con media_upload)")


if __name__ == "__main__":
    main()
