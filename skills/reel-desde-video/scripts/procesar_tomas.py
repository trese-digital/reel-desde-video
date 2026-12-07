"""Procesa las tomas y deja el "fondo" del reel (sin textos, sin audio), según el bloque `estilo` de
tomas.json. Sin `estilo` el resultado es NEUTRO: solo une las tomas (sin color, estabilización, acercamiento,
viñeta ni transiciones). Cada efecto se activa en `estilo` (global) o en la toma (que lo sobreescribe):
  - color: "ninguno" | "cine" | "natural" | "lut:ruta/archivo.cube"            (ver references/estilos.md)
  - estabilizar: vidstab de 2 pasadas (la toma puede decir estabilizar: true/false)
  - acercamiento (0-0.08) y alternar; viñeta (0-0.5); transiciones ("corte" | "auto" | lista)
  - por toma: velocidad (cámara lenta/rápida), zoom propio, color propio
Al final extiende el fondo con la última toma congelada (el acercamiento sigue) lo que las capas se extiendan
después de la última toma (p. ej. un cierre), para que nunca quede sobre negro.
Salida con un cuadro clave por segundo (-g fps) para que Hyperframes no se congele al buscar.

ENTRADA (opcional):
  - camino SIN IA: omítela, o pasa la carpeta de videos. El script prepara solo las tomas desde los
    originales (equivale a `preparar_tomas.py --alto <salida.alto>`).
  - camino CON IA: un .mp4 que contiene SOLO las tomas, en orden (p. ej. el resultado escalado).

Uso: python procesar_tomas.py <tomas.json> [entrada] <fondo.mp4>
Tarda ~20 s por toma en CPU si hay estabilización o acercamiento (menos si el estilo es neutro).
"""
import argparse
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

from _comun import (EXTENSIONES_VIDEO, Plan, contar_cuadros, error, exigir_herramientas, ffmpeg, unir_tomas)

# Look "cine" (no cambiar sin comparar contra el original: está afinado a ojo)
GRADE = ("curves=master='0/0.035 0.25/0.215 0.5/0.5 0.75/0.79 1/0.965',"
         "colorbalance=rs=-0.02:bs=0.05:rm=0.02:bm=-0.01:rh=0.05:gh=0.015:bh=-0.05,"
         "eq=saturation=1.07:contrast=1.03,"
         "split[a][b];[b]gblur=sigma=28[bl];[a][bl]blend=all_mode=screen:all_opacity=0.11,cas=0.3")
# Look "natural": solo una corrección suave
NATURAL = "eq=saturation=1.05:contrast=1.03,cas=0.25"


def cadena_color(plan, valor, tmp, luts):
    """Filtro de ffmpeg para un valor de `color` ('' = ninguno). Los LUT se copian a la carpeta temporal
    (así no hay que escapar rutas con ':' de Windows)."""
    if valor == "ninguno":
        return ""
    if valor == "cine":
        return GRADE
    if valor == "natural":
        return NATURAL
    ruta = plan.resolver(valor[4:])
    if not ruta.is_file():
        error(f"el LUT '{valor[4:]}' no existe (se busca relativo a la carpeta de tomas.json)")
    if str(ruta) not in luts:
        luts[str(ruta)] = f"lut{len(luts)}.cube"
        shutil.copy2(ruta, tmp / luts[str(ruta)])
    return f"lut3d=file={luts[str(ruta)]}"


def main():
    ap = argparse.ArgumentParser(description="Aplica el estilo de tomas.json a las tomas y deja el fondo sin textos.")
    ap.add_argument("tomas")
    ap.add_argument("resto", nargs="+", metavar="[entrada] fondo",
                    help="[entrada] fondo.mp4  (entrada: mp4 con solo las tomas, o la carpeta de videos; omitirla = sin IA)")
    a = ap.parse_args()
    if len(a.resto) > 2:
        error("demasiados argumentos. Uso: procesar_tomas.py <tomas.json> [entrada] <fondo.mp4>")
    entrada_arg, fondo_arg = (a.resto[0] if len(a.resto) == 2 else None), a.resto[-1]
    exigir_herramientas("ffmpeg", "ffprobe")

    plan = Plan(a.tomas)
    W, H, FPS = plan.ancho, plan.alto, plan.fps
    fondo = Path(fondo_arg).resolve()
    if fondo.suffix.lower() != ".mp4":
        error(f"el último argumento debe ser el fondo de salida (.mp4), no '{fondo_arg}'. "
              "Uso: procesar_tomas.py <tomas.json> [entrada] <fondo.mp4>")
    fondo.parent.mkdir(parents=True, exist_ok=True)

    # validar la entrada antes de gastar tiempo
    entrada = None
    if entrada_arg is not None:
        entrada = Path(entrada_arg).resolve()
        if not entrada.exists():
            error(f"la entrada '{entrada_arg}' no existe. Pasa un .mp4 con solo las tomas, la carpeta de videos, o nada.")
        if entrada.is_dir():
            if entrada != plan.videos:
                print(f"aviso: '{entrada_arg}' es una carpeta; se usan los originales de tomas.json ({plan.videos})")
            entrada = None
        elif entrada.suffix.lower() not in EXTENSIONES_VIDEO:
            error(f"la entrada '{entrada_arg}' no es un video ({', '.join(EXTENSIONES_VIDEO)}) ni una carpeta.")

    est = plan.estilo
    n_tomas, ext = len(plan.nf), plan.cuadros_extension
    zooms = [plan.zoom(k) for k in range(n_tomas)]
    trans = plan.transiciones()
    vineta = est["vineta"]
    hay_bucle = vineta > 0 or any(z[0] > 0 for z in zooms) or bool(trans)
    t_ini = time.time()
    print(f"estilo: color={est['color']} estabilizar={est['estabilizar']} acercamiento={est['acercamiento']} "
          f"alternar={est['alternar']} vineta={vineta} transiciones="
          f"{est['transiciones'] if isinstance(est['transiciones'], str) else len(trans)}", flush=True)
    print(f"{n_tomas} tomas, {plan.dur_tomas:.1f} s + {ext / FPS:.1f} s de extensión para las capas", flush=True)

    with tempfile.TemporaryDirectory(prefix="reel_", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        if entrada is None:
            print("preparando tomas desde los originales (sin IA)...", flush=True)
            entrada = tmp / "nativo.mp4"
            unir_tomas(plan, list(range(n_tomas)), H, entrada)
        real = contar_cuadros(entrada)
        if real != plan.total_cuadros:
            error(f"la entrada tiene {real} cuadros y tomas.json suma {plan.total_cuadros}. "
                  "La entrada debe contener SOLO las tomas, en orden (usa preparar_tomas.py).")

        # 1-3) por toma: corte exacto por cuadros, estabilización (vidstab; el .trf se escribe relativo al
        # cwd = tmp) y color, cada uno solo si el estilo lo pide
        partes, luts = [], {}
        for k, n in enumerate(plan.nf):
            ini = plan.inicios[k]
            raw, trf, out = f"u{k:02d}-raw.mp4", f"u{k:02d}.trf", f"u{k:02d}.mp4"
            print(f"toma {k + 1}/{n_tomas} ({time.time() - t_ini:.0f} s transcurridos)", flush=True)
            ffmpeg("-i", entrada, "-an", "-vf",
                   f"fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1,trim=start_frame={ini}:end_frame={ini + n},setpts=PTS-STARTPTS",
                   "-c:v", "libx264", "-crf", "10", raw, cwd=tmp)
            filtros = []
            if plan.estabilizar(k):
                ffmpeg("-i", raw, "-vf", f"vidstabdetect=shakiness=6:accuracy=12:result={trf}", "-f", "null", "-", cwd=tmp)
                filtros.append(f"vidstabtransform=input={trf}:smoothing=30:zoom=3:interpol=bicubic")
            color = cadena_color(plan, plan.color(k), tmp, luts)
            if color:
                filtros.append(color)
            ffmpeg("-i", raw, "-filter_complex", ",".join(filtros) or "null", "-frames:v", n,
                   "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", out, cwd=tmp)
            partes.append(out)
        (tmp / "lista.txt").write_text("".join(f"file '{p}'\n" for p in partes), encoding="utf-8")
        ffmpeg("-f", "concat", "-safe", "0", "-i", "lista.txt", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p",
               "-r", FPS, "cadena.mp4", cwd=tmp)
        total = plan.total_cuadros + ext

        if not hay_bucle:
            # estilo neutro: sin acercamiento, viñeta ni transiciones; solo se extiende con el último cuadro
            print("sin acercamiento, viñeta ni transiciones: codificación directa", flush=True)
            pad = f"tpad=stop_mode=clone:stop_duration={ext / FPS:.6f}" if ext else "null"
            ffmpeg("-i", tmp / "cadena.mp4", "-vf", pad, "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                   "-g", FPS, "-pix_fmt", "yuv420p", "-movflags", "+faststart", fondo)
        else:
            _bucle(plan, tmp, fondo, zooms, trans, vineta, total, t_ini)
    print(f"{fondo}  {total} cuadros  {total / FPS:.2f} s (tomas {plan.dur_tomas:.2f} s + extensión {ext / FPS:.2f} s)  "
          f"en {time.time() - t_ini:.0f} s")
    print(f"inicios de toma (s): {[round(s / FPS, 2) for s in plan.inicios[:-1]]}")


def _bucle(plan, tmp, fondo, zooms, trans, vineta, total, t_ini):
    """Acercamiento, viñeta y transiciones, cuadro por cuadro (más la extensión final)."""
    W, H, FPS = plan.ancho, plan.alto, plan.fps
    starts = np.array(plan.inicios)
    negros = [(t["frame"], t["h"]) for t in trans if t["tipo"] == "fundido_negro"]
    blancos = [(t["frame"], t["h"]) for t in trans if t["tipo"] == "destello_blanco"]
    cruzados = [(t["frame"], t["n"]) for t in trans if t["tipo"] == "fundido_cruzado"]
    guardar = {d - 1 for d, _ in cruzados}  # cuadro saliente que se congela durante el disolvente
    vig = None
    if vineta > 0:
        yy, xx = np.mgrid[0:H, 0:W]
        vig = (1 - vineta * (((xx - W / 2) / (W / 2)) ** 2 * 0.6 + ((yy - H / 2) / (H / 2)) ** 2 * 0.5)).clip(0.35, 1)[..., None]
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(tmp / "cadena.mp4"), "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                            "-g", str(FPS), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(fondo)],
                           stdin=subprocess.PIPE)
    ultimo, congelados = None, {}
    for i in range(total):
        if i < plan.total_cuadros:
            b = dec.stdout.read(W * H * 3)
            if len(b) == W * H * 3:
                ultimo = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if ultimo is None:
            error("no se pudo decodificar la cadena intermedia")
        k = int(np.searchsorted(starts, min(i, plan.total_cuadros - 1), side="right") - 1)
        Z, sentido = zooms[k]
        u = (i - starts[k]) / plan.nf[k]  # pasa de 1 en la extensión: el movimiento sigue al mismo ritmo
        if Z == 0:
            z = 1.0
        elif sentido == "in":
            z = 1 + Z * u
        else:  # aleja (1+Z -> 1); en la extensión vuelve a acercar desde 1
            z = 1 + Z * (1 - u if u <= 1 else u - 1)
        base = (ultimo * vig).astype(np.uint8) if vig is not None else ultimo
        if z != 1.0:
            cw, ch = W / z, H / z
            img = Image.fromarray(base).transform(
                (W, H), Image.EXTENT, ((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2), Image.BICUBIC)
            fr = np.asarray(img).astype(np.float32)
        else:
            fr = base.astype(np.float32)
        if i in guardar:
            congelados[i + 1] = fr.copy()
        if i < plan.total_cuadros:
            for d, n in cruzados:  # disolvente: la toma saliente queda congelada y se funde con la entrante
                if d <= i < d + n:
                    al = (i - d + 1) / (n + 1)
                    fr = congelados[d] * (1 - al) + fr * al
            f = 1.0
            for d, h in negros:  # fundido a negro: nunca llega a negro puro (mínimo 25 % de luz)
                dist = abs(i - d) if i >= d else abs(i - d + 1)
                if dist < h:
                    f = min(f, 0.25 + 0.75 * (dist / h))
            if f < 1.0:
                fr = fr * f
            for d, h in blancos:
                dist = abs(i - d) if i >= d else abs(i - d + 1)
                if dist < h:
                    w = 0.85 * (1 - dist / h)
                    fr = fr * (1 - w) + 255 * w
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
        if i % 150 == 149:
            print(f"acercamiento y viñeta: cuadro {i + 1}/{total} ({time.time() - t_ini:.0f} s)", flush=True)
    enc.stdin.close()
    enc.wait()
    dec.stdout.close()
    dec.wait()


if __name__ == "__main__":
    main()
