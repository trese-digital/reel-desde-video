"""Exporta el render de Hyperframes: grano fino, audio a -14 LUFS, H.264 en 2 pasadas con el bitrate
calculado para quedar bajo un tamaño máximo (deja ~5 % de margen) y una copia ligera para celular.

El bitrate de video es el menor entre el que cabe en --mb y el tope --mbps-max (16 Mbps por defecto).
Con --tomas lee `estilo.grano` (0 por defecto) y avisa si el material de origen es de baja resolución (< 720 px).

Uso: python exportar.py <render.mp4> <salida.mp4> [--mb 100] [--mbps-max 16] [--grano 3] [--tomas tomas.json] [--sin-movil]
Genera <salida.mp4> y <salida>-movil.mp4 (crf 23, audio 128k).
"""
import argparse
import os
import tempfile
from pathlib import Path

from _comun import duracion, error, exigir_herramientas, ffmpeg, tiene_audio

LOUDNORM = "loudnorm=I=-14:TP=-1.5:LRA=11"
AUDIO_KBPS = 192


def main():
    ap = argparse.ArgumentParser(description="Exporta en alta calidad bajo un tamaño máximo + copia para celular.")
    ap.add_argument("render")
    ap.add_argument("salida")
    ap.add_argument("--mb", type=float, default=100.0, help="tamaño máximo en MB (100)")
    ap.add_argument("--mbps-max", type=float, default=16.0,
                    help="tope de bitrate de video en Mbps (16); 0 = sin tope. Evita inflar reels cortos hasta --mb")
    ap.add_argument("--tomas", help="tomas.json: avisa si la resolución de origen es baja (< 720 px efectivos)")
    ap.add_argument("--grano", type=int, default=None,
                    help="intensidad del grano fino (0 = sin grano). Por defecto: estilo.grano de --tomas, o 0")
    ap.add_argument("--sin-movil", action="store_true", help="no generar la copia ligera")
    a = ap.parse_args()
    exigir_herramientas("ffmpeg", "ffprobe")

    origen, salida = Path(a.render), Path(a.salida)
    if not origen.is_file():
        error(f"no existe {origen}")
    if origen.resolve() == salida.resolve():
        error("la salida no puede ser el mismo archivo que el render")
    salida.parent.mkdir(parents=True, exist_ok=True)
    dur = duracion(origen)
    if dur <= 0:
        error("no pude leer la duración del render")
    audio = tiene_audio(origen)
    if not audio:
        print("AVISO: el render no tiene audio (sin música): el reel sale mudo. Dilo en la entrega.")
    grano = a.grano
    if a.tomas:
        from _comun import Plan, dimensiones, lado_efectivo
        plan = Plan(a.tomas)
        if grano is None:
            grano = int(round(plan.estilo["grano"]))
        bajos = sorted({(plan.tomas[i]["video"], lado_efectivo(*dimensiones(plan.archivo_video(i))))
                        for i in range(len(plan.tomas))}, key=lambda x: x[1])
        bajos = [(n, px) for n, px in bajos if px < 720]
        if bajos:
            print("AVISO: resolución de origen baja (ancho efectivo en 9:16 < 720 px; se ve suave al ampliar a 1080x1920): "
                  + ", ".join(f"{n} ({px} px)" for n, px in bajos))

    # presupuesto: 95 % del tope, menos el audio
    total_bits = a.mb * 1_000_000 * 8 * 0.95  # MB decimales (1 MB = 1,000,000 bytes): el caso estricto
    audio_bits = AUDIO_KBPS * 1000 * dur if audio else 0
    kbps_tamano = int((total_bits - audio_bits) / dur / 1000)
    if kbps_tamano < 500:
        error(f"con {a.mb} MB y {dur:.1f} s el bitrate de video sería {kbps_tamano} kbps: sube --mb")
    # tope de bitrate: un reel corto no necesita llenar el tamaño máximo
    kbps = kbps_tamano
    limite = f"límite de tamaño --mb {a.mb:g}"
    if a.mbps_max > 0 and a.mbps_max * 1000 < kbps_tamano:
        kbps = int(a.mbps_max * 1000)
        limite = f"tope --mbps-max {a.mbps_max:g}"
    print(f"duración {dur:.2f} s, bitrate de video elegido {kbps} kbps ({kbps / 1000:.1f} Mbps; lo fija el {limite}; "
          f"por tamaño cabrían {kbps_tamano} kbps)")

    grano = grano or 0
    print(f"grano: {grano}" + ("" if grano else " (sin grano)"))
    vf = f"noise=alls={grano}:allf=t" if grano > 0 else "null"
    with tempfile.TemporaryDirectory(prefix="exportar_", ignore_cleanup_errors=True) as tmp:
        log = str(Path(tmp) / "pase")
        base = ["-i", origen, "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-b:v", f"{kbps}k",
                "-pix_fmt", "yuv420p", "-passlogfile", log]
        print("pasada 1/2", flush=True)
        ffmpeg(*base, "-pass", "1", "-an", "-f", "null", os.devnull)
        print("pasada 2/2", flush=True)
        aud = (["-af", LOUDNORM, "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k", "-ar", "48000"] if audio else ["-an"])
        ffmpeg(*base, "-pass", "2", *aud, "-movflags", "+faststart", salida)
    mb = salida.stat().st_size / 1_000_000
    print(f"{salida}  {mb:.1f} MB")
    if mb > a.mb:
        print(f"AVISO: pesa más que el tope de {a.mb} MB; vuelve a correr con --mb menor.")

    if not a.sin_movil:
        movil = salida.with_name(salida.stem + "-movil.mp4")
        aud = (["-af", LOUDNORM, "-c:a", "aac", "-b:a", "128k", "-ar", "48000"] if audio else ["-an"])
        ffmpeg("-i", origen, "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
               *aud, "-movflags", "+faststart", movil)
        print(f"{movil}  {movil.stat().st_size / 1_000_000:.1f} MB")


if __name__ == "__main__":
    main()
