"""Desmenuza un reel de REFERENCIA (URL o archivo .mp4) en una receta medible: cortes, ritmo, BPM, color,
movimiento de cámara y pistas de texto en pantalla, más hojas de revisión para mirar a ojo.

La referencia es solo para ANALIZAR: se replica el formato y la técnica con el material del usuario, nunca su
contenido (música, logo, textos literales, material). No la redistribuyas ni la publiques.

Salida en <carpeta_salida>:
  receta.json            medidas (ver references/referencias.md)
  hoja_tomas.jpg         un cuadro por toma, con su marca de tiempo
  hoja_densa_N.jpg       un cuadro cada ~0.33 s (para ver animaciones de texto)
  <id>.mp4               solo si se descargó de una URL

Uso: python desmenuzar_referencia.py <url|archivo.mp4> <carpeta_salida> [--umbral 0.28]
La descarga usa yt-dlp (pip install yt-dlp) y quita de la URL todo lo que va después de `?`.
"""
import argparse
import json
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

import numpy as np

from _audio import estimar_bpm, leer_audio
from _comun import error, exigir_herramientas, ffprobe_json, fuente

ANCHO_A, ALTO_A = 270, 480   # resolución de análisis
FPS_A = 15                   # cuadros por segundo de análisis
TIL_W, TIL_H = 216, 384      # tamaño de cada cuadro en las hojas
COLUMNAS = 6
PASO_DENSA = 1 / 3           # ~0.33 s entre cuadros de la hoja densa
POR_HOJA_DENSA = 24


# --------------------------------------------------------------------------------------------
# Fuente: URL (yt-dlp) o archivo
# --------------------------------------------------------------------------------------------
def limpiar_url(url):
    """Quita los parámetros de rastreo: todo lo que va después de `?` (y de `#`)."""
    return url.split("#")[0].split("?")[0]


def descargar(url, salida):
    if shutil.which("yt-dlp") is None:
        error("no encuentro yt-dlp. Instálalo con `pip install yt-dlp` (o `winget install yt-dlp`) y vuelve a intentar, "
              "o pasa un archivo .mp4 descargado.")
    limpia = limpiar_url(url)
    partes = [s for s in urlparse(limpia).path.split("/") if s]
    vid = re.sub(r"[^A-Za-z0-9_-]", "_", partes[-1] if partes else "referencia")
    print(f"descargando (URL sin parámetros): {limpia}", flush=True)
    r = subprocess.run(["yt-dlp", "--no-cookies-from-browser", "--no-playlist", "-f", "mp4/best",
                        "-o", str(salida / f"{vid}.%(ext)s"), limpia], capture_output=True, text=True)
    if r.returncode != 0:
        error("yt-dlp no pudo descargar la referencia (¿video privado, URL mal copiada o requiere sesión?):\n"
              + "\n".join((r.stderr or r.stdout).strip().splitlines()[-6:]))
    candidatos = [p for p in salida.glob(f"{vid}.*") if p.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv")]
    if not candidatos:
        error("yt-dlp terminó sin dejar un video en la carpeta de salida")
    return max(candidatos, key=lambda p: p.stat().st_size), vid


# --------------------------------------------------------------------------------------------
# Medidas básicas
# --------------------------------------------------------------------------------------------
def info_video(f):
    d = ffprobe_json(f, "-show_entries", "stream=codec_type,width,height,r_frame_rate,duration:format=duration")
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not v:
        error(f"{f} no tiene pista de video")
    num, den = v["r_frame_rate"].split("/")
    fps = float(num) / float(den) if float(den) else 0.0
    dur = float(d["format"].get("duration") or v.get("duration") or 0)
    return {"duracion": round(dur, 3), "ancho": int(v["width"]), "alto": int(v["height"]), "fps": round(fps, 2),
            "audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def detectar_cortes(f, umbral):
    """Cortes con la detección de escena de ffmpeg: select='gt(scene,umbral)',showinfo."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-an", "-vf", f"select='gt(scene,{umbral})',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True)
    return [round(float(t), 3) for t in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def ritmo(duraciones):
    if not duraciones:
        return {}
    r = {"duraciones": [round(d, 2) for d in duraciones], "mediana": round(statistics.median(duraciones), 2),
         "min": round(min(duraciones), 2), "max": round(max(duraciones), 2), "tendencia": "n/d (muy pocas tomas)"}
    if len(duraciones) >= 4:
        mitad = len(duraciones) // 2
        a, b = statistics.mean(duraciones[:mitad]), statistics.mean(duraciones[-mitad:])
        r["tendencia"] = "acelera" if b < a * 0.8 else ("frena" if b > a * 1.25 else "estable")
    return r


# Audio: el BPM, la fase y los cortes en el beat viven en _audio.py (compartido con beat.py)


# --------------------------------------------------------------------------------------------
# Cuadros: color, movimiento de cámara, pistas de texto
# --------------------------------------------------------------------------------------------
def leer_cuadros(f):
    import cv2  # noqa: F401  (se valida antes de decodificar)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-an", "-vf",
                        f"fps={FPS_A},scale={ANCHO_A}:{ALTO_A}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    tam = ANCHO_A * ALTO_A * 3
    n = len(r.stdout) // tam
    return np.frombuffer(r.stdout[:n * tam], np.uint8).reshape(n, ALTO_A, ANCHO_A, 3)


def color_de(frames):
    import cv2
    luma = np.array([cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.float32) for f in frames])
    hsv = np.array([cv2.cvtColor(f, cv2.COLOR_RGB2HSV) for f in frames])
    rgb = frames.reshape(-1, 3).mean(axis=0)
    l_media, contraste = float(luma.mean()), float(luma.std())
    sat = float(hsv[..., 1].mean() / 255)
    temp = float((rgb[0] - rgb[2]) / 255 * 100)
    etiqueta = [
        "oscuro" if l_media < 70 else ("claro" if l_media > 170 else "luz media"),
        "contraste bajo" if contraste < 35 else ("contraste alto" if contraste > 65 else "contraste medio"),
        "poco saturado" if sat < 0.2 else ("muy saturado" if sat > 0.45 else "saturación media"),
        "cálido" if temp > 8 else ("frío" if temp < -8 else "neutro"),
    ]
    return {"luma": round(l_media, 1), "contraste": round(contraste, 1), "saturacion": round(sat, 2),
            "temperatura": round(temp, 1), "etiqueta": ", ".join(etiqueta)}


def movimiento_de(frames):
    """Clasifica el movimiento de cámara con puntos de seguimiento + transformación de similitud (robusta a lo
    que se mueve dentro de la escena). Magnitudes como % del ancho del cuadro por segundo."""
    import cv2
    if len(frames) < 4:
        return {"tipo": "sin datos"}
    gris = [cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in frames]
    tx, ty, esc = [], [], []
    for a, b in zip(gris[:-1], gris[1:]):
        p0 = cv2.goodFeaturesToTrack(a, 120, 0.01, 8)
        if p0 is None or len(p0) < 12:
            continue
        p1, st, _ = cv2.calcOpticalFlowPyrLK(a, b, p0, None, winSize=(21, 21), maxLevel=2)
        ok = st.ravel() == 1
        if ok.sum() < 12:
            continue
        m, _ = cv2.estimateAffinePartial2D(p0[ok], p1[ok], method=cv2.RANSAC, ransacReprojThreshold=2.0)
        if m is None:
            continue
        s = float(np.hypot(m[0, 0], m[0, 1]))
        tx.append(float(m[0, 2]))
        ty.append(float(m[1, 2]))
        esc.append(s - 1.0)
    if len(tx) < 3:
        return {"tipo": "sin datos"}
    tx, ty, esc = np.array(tx), np.array(ty), np.array(esc)
    k = 100.0 * FPS_A / ANCHO_A  # px/cuadro -> % del ancho por segundo
    vx, vy = float(np.median(tx)) * k, float(np.median(ty)) * k
    velocidad = float(np.hypot(vx, vy))
    zoom = float(np.median(esc)) * 100 * FPS_A  # % de escala por segundo
    jitter = float(np.hypot(tx - np.median(tx), ty - np.median(ty)).mean()) * k
    if abs(zoom) >= 4.0 and abs(zoom) > velocidad * 0.7:
        tipo = "zoom in" if zoom > 0 else "zoom out"
    elif velocidad >= 6.0:
        h = abs(vx) >= abs(vy)
        direccion = (("izquierda" if vx > 0 else "derecha") if h else ("abajo" if vy > 0 else "arriba"))
        tipo = f"paneo hacia {direccion}"  # la imagen se mueve al lado contrario de la cámara
    elif jitter >= 1.2:
        tipo = "en mano"
    elif velocidad < 2.0 and jitter < 1.2:
        tipo = "quieta" if abs(zoom) < 2.5 else ("zoom lento in" if zoom > 0 else "zoom lento out")
    else:
        tipo = "deriva lenta"
    return {"tipo": tipo, "velocidad_pct_s": round(velocidad, 1), "zoom_pct_s": round(zoom, 1),
            "vibracion_pct_s": round(jitter, 1)}


def zonas_texto(frames):
    """PISTA de texto en pantalla: bordes que se mantienen estables entre cuadros y se agrupan en franjas
    horizontales. No lee el texto; con cámara fija también marca fondo detallado. Léelo en las hojas."""
    import cv2
    if len(frames) < 4:
        return []
    bordes = np.array([cv2.Canny(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), 80, 200) > 0 for f in frames], np.float32)
    estable = (bordes.mean(axis=0) > 0.7).astype(np.uint8) * 255
    cerrado = cv2.dilate(estable, cv2.getStructuringElement(cv2.MORPH_RECT, (17, 5)))
    cs, _ = cv2.findContours(cerrado, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    zonas = []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        if w < 50 or h < 12 or w / h < 2.0 or w > ANCHO_A * 0.97:
            continue
        dens = float((estable[y:y + h, x:x + w] > 0).mean())
        if dens < 0.08:
            continue
        cy = (y + h / 2) / ALTO_A
        zonas.append({"zona": "arriba" if cy < 0.33 else ("centro" if cy < 0.66 else "abajo"),
                      "caja": [round(x / ANCHO_A, 2), round(y / ALTO_A, 2), round((x + w) / ANCHO_A, 2),
                               round((y + h) / ALTO_A, 2)], "densidad": round(dens, 2), "_p": dens * w})
    zonas.sort(key=lambda z: -z["_p"])
    for z in zonas:
        z.pop("_p")
    return zonas[:3]


# --------------------------------------------------------------------------------------------
# Hojas de revisión
# --------------------------------------------------------------------------------------------
def cuadro_en(f, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(f), "-frames:v", "1",
                        "-vf", f"scale={TIL_W}:{TIL_H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    if len(r.stdout) < TIL_W * TIL_H * 3:
        return np.zeros((TIL_H, TIL_W, 3), np.uint8)
    return np.frombuffer(r.stdout[:TIL_W * TIL_H * 3], np.uint8).reshape(TIL_H, TIL_W, 3)


def hoja(items, destino):
    """items = [(etiqueta, arreglo RGB)] -> JPG en rejilla de COLUMNAS columnas."""
    from PIL import Image, ImageDraw
    filas = (len(items) + COLUMNAS - 1) // COLUMNAS
    h = Image.new("RGB", (COLUMNAS * TIL_W, filas * (TIL_H + 26)), "black")
    fnt = fuente(18)
    for i, (et, arr) in enumerate(items):
        x, y = (i % COLUMNAS) * TIL_W, (i // COLUMNAS) * (TIL_H + 26)
        ImageDraw.Draw(h).text((x + 4, y + 3), et, font=fnt, fill="yellow")
        h.paste(Image.fromarray(arr), (x, y + 26))
    h.save(destino, quality=88)
    return destino.name


def generar_hojas(f, tomas, dur, salida):
    nombres = []
    items = [(f"#{t['n']} {t['inicio']:.2f}s", cuadro_en(f, (t["inicio"] + t["fin"]) / 2)) for t in tomas]
    nombres.append(hoja(items, salida / "hoja_tomas.jpg"))
    tiempos = [k * PASO_DENSA for k in range(int(dur / PASO_DENSA) + 1) if k * PASO_DENSA < dur]
    for i in range(0, len(tiempos), POR_HOJA_DENSA):
        trozo = tiempos[i:i + POR_HOJA_DENSA]
        nombres.append(hoja([(f"{t:.2f}s", cuadro_en(f, t)) for t in trozo],
                            salida / f"hoja_densa_{i // POR_HOJA_DENSA + 1}.jpg"))
    return nombres


# --------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Descompone un reel de referencia en una receta medible (receta.json) y hojas de revisión.")
    ap.add_argument("fuente", help="URL pública del reel o ruta a un .mp4")
    ap.add_argument("carpeta_salida")
    ap.add_argument("--umbral", type=float, default=0.28, help="umbral de detección de escena de ffmpeg (0.28)")
    a = ap.parse_args()
    exigir_herramientas("ffmpeg", "ffprobe")
    try:
        import cv2  # noqa: F401
    except ImportError:
        error("falta opencv-python: pip install -r requirements.txt")
    salida = Path(a.carpeta_salida)

    if re.match(r"^https?://", a.fuente):
        salida.mkdir(parents=True, exist_ok=True)
        archivo, vid = descargar(a.fuente, salida)
        origen = f"URL sin parámetros ({limpiar_url(a.fuente)})"
    else:
        archivo = Path(a.fuente)
        if not archivo.is_file():
            error(f"no existe el archivo '{a.fuente}' (pasa una URL http(s) o la ruta de un .mp4)")
        salida.mkdir(parents=True, exist_ok=True)
        vid, origen = archivo.stem, f"archivo {archivo.name}"

    inf = info_video(archivo)
    dur = inf["duracion"]
    cortes = [c for c in detectar_cortes(archivo, a.umbral) if 0 < c < dur]
    limites = [0.0] + cortes + [dur]
    tomas = [{"n": i, "inicio": round(limites[i], 3), "fin": round(limites[i + 1], 3),
              "dur": round(limites[i + 1] - limites[i], 3)} for i in range(len(limites) - 1)]
    rt = ritmo([t["dur"] for t in tomas])

    audio = {"bpm": None, "nota": "sin pista de audio"}
    if inf["audio"]:
        x, sr = leer_audio(archivo)
        audio = estimar_bpm(x, sr, cortes)

    frames = leer_cuadros(archivo)
    for t in tomas:
        i0, i1 = int((t["inicio"] + 0.1) * FPS_A), int((t["fin"] - 0.05) * FPS_A)
        fr = frames[i0:i1] if i1 - i0 >= 4 else frames[int(t["inicio"] * FPS_A):max(int(t["fin"] * FPS_A), int(t["inicio"] * FPS_A) + 1)]
        t["color"] = color_de(fr) if len(fr) else {}
        t["movimiento"] = movimiento_de(fr) if len(fr) else {"tipo": "sin datos"}
        t["zonas_texto"] = zonas_texto(fr) if len(fr) else []

    pesos = np.array([t["dur"] for t in tomas])
    med = lambda k: float(np.average([t["color"].get(k, 0) for t in tomas], weights=pesos))
    luma, cont, sat, temp = med("luma"), med("contraste"), med("saturacion"), med("temperatura")
    look = {"luma": round(luma, 1), "contraste": round(cont, 1), "saturacion": round(sat, 2), "temperatura": round(temp, 1),
            "etiqueta": ", ".join([
                "oscuro" if luma < 70 else ("claro" if luma > 170 else "luz media"),
                "contraste bajo" if cont < 35 else ("contraste alto" if cont > 65 else "contraste medio"),
                "poco saturado" if sat < 0.2 else ("muy saturado" if sat > 0.45 else "saturación media"),
                "cálido" if temp > 8 else ("frío" if temp < -8 else "neutro")])}
    tipos = [t["movimiento"]["tipo"] for t in tomas]
    mov = {k: tipos.count(k) for k in sorted(set(tipos))}

    hojas = generar_hojas(archivo, tomas, dur, salida)
    receta = {"origen": origen, "aviso": "Solo para analizar: se replica el formato y la técnica, no el contenido "
              "(música, logo, textos, material). No se redistribuye.",
              "video": inf, "cortes": cortes, "ritmo": rt, "audio": audio, "look": look,
              "movimientos": mov, "tomas": tomas, "hojas": hojas,
              "nota_textos": "zonas_texto es solo una pista (bordes estables); lee el texto real mirando las hojas."}
    (salida / "receta.json").write_text(json.dumps(receta, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- resumen legible
    print(f"\n=== {vid}: {inf['ancho']}x{inf['alto']} a {inf['fps']} fps, {dur:.2f} s, "
          f"{'con' if inf['audio'] else 'sin'} audio ===")
    print(f"Cortes: {len(cortes)}  en {cortes}")
    if rt:
        print(f"Tomas: {len(tomas)}; duración mediana {rt['mediana']} s (mín {rt['min']}, máx {rt['max']}); ritmo {rt['tendencia']}")
    if audio.get("bpm"):
        cb = audio["cortes_en_beat"]
        extra = (f"; cortes en {cb['rejilla']}: {cb['en_beat']}/{cb['total']} (azar {cb['azar']:.0%}) -> {cb['veredicto']}"
                 if "en_beat" in cb else f"; cortes en el beat: {cb['veredicto']}")
        print(f"Audio: ~{audio['bpm']} BPM (confianza {audio['confianza']}){extra}")
    else:
        print(f"Audio: {audio.get('nota')}")
    print(f"Look: {look['etiqueta']} (luma {look['luma']}, contraste {look['contraste']}, sat {look['saturacion']})")
    print(f"Movimiento de cámara: {mov}")
    for t in tomas:
        z = t["zonas_texto"][0]["zona"] + f" ({t['zonas_texto'][0]['densidad']})" if t["zonas_texto"] else "-"
        print(f"  #{t['n']:<2} {t['inicio']:6.2f}-{t['fin']:6.2f} s ({t['dur']:.2f}) {t['movimiento']['tipo']:<18} "
              f"{t['color'].get('etiqueta', '')}  texto?: {z}")
    print(f"\nreceta.json y hojas en {salida}: {', '.join(hojas)}")
    print("Mira las hojas para leer el texto real y las animaciones; las pistas de texto son solo eso.")


if __name__ == "__main__":
    main()
