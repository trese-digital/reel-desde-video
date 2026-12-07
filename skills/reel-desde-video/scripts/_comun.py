"""Utilidades compartidas por los scripts de reel-desde-video.

No se ejecuta solo: lo importan los demás scripts. Todo es Python puro + subprocess a ffmpeg/ffprobe,
para que funcione igual en Windows, macOS y Linux.
"""
import json
import math
import re
import subprocess
import sys
import shutil
from fractions import Fraction
from pathlib import Path

PROPORCION = 9 / 16
EXTENSIONES_VIDEO = (".mp4", ".mov", ".m4v", ".webm", ".mkv")


def error(mensaje):
    """Imprime el error en stderr y termina con código 1."""
    print(f"ERROR: {mensaje}", file=sys.stderr)
    sys.exit(1)


def exigir_herramientas(*nombres):
    faltan = [n for n in nombres if shutil.which(n) is None]
    if faltan:
        error(f"no encuentro {', '.join(faltan)} en el PATH. Instálalo (ffmpeg incluye ffprobe) y vuelve a intentar.")


def ffmpeg(*args, cwd=None):
    """Corre ffmpeg en silencio; si falla, muestra el final del mensaje de error y termina."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)],
                       cwd=cwd, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        error("ffmpeg falló:\n" + "\n".join(r.stderr.strip().splitlines()[-12:]))


def ffprobe_json(ruta, *extra):
    r = subprocess.run(["ffprobe", "-v", "error", "-of", "json", *extra, str(ruta)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        error(f"ffprobe no pudo leer {ruta}: {r.stderr.strip()}")
    return json.loads(r.stdout or "{}")


def dimensiones(ruta):
    """(ancho, alto) tal como se ven al reproducir (respeta la rotación del celular)."""
    d = ffprobe_json(ruta, "-select_streams", "v",
                     "-show_entries", "stream=width,height:stream_side_data=rotation:stream_tags=rotate"
                                      ":stream_disposition=attached_pic")
    # ignora las carátulas incrustadas (attached_pic): ffmpeg tampoco las usa como video principal
    reales = [s for s in d.get("streams", []) if not s.get("disposition", {}).get("attached_pic")]
    if not reales:
        error(f"{ruta} no tiene pista de video")
    s = reales[0]
    w, h = int(s["width"]), int(s["height"])
    giro = 0
    for sd in s.get("side_data_list", []) or []:
        if "rotation" in sd:
            giro = int(float(sd["rotation"]))
    if not giro and s.get("tags", {}).get("rotate"):
        giro = int(float(s["tags"]["rotate"]))
    if abs(giro) % 180 == 90:
        w, h = h, w
    return w, h


def lado_efectivo(w, h):
    """Ancho útil (px) del video al llevarlo a 9:16: los horizontales se recortan a h*9/16 de ancho."""
    return int(h * PROPORCION) if w > h else min(w, int(h * PROPORCION))


def duracion(ruta):
    d = ffprobe_json(ruta, "-show_entries", "format=duration")
    return float(d.get("format", {}).get("duration", 0) or 0)


def tiene_audio(ruta):
    d = ffprobe_json(ruta, "-select_streams", "a:0", "-show_entries", "stream=codec_type")
    return bool(d.get("streams"))


def contar_cuadros(ruta):
    """Cuenta los cuadros reales de la pista de video (decodifica; tarda unos segundos)."""
    d = ffprobe_json(ruta, "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames")
    return int(d["streams"][0]["nb_read_frames"])


def unir_tomas(plan, idx, alto, salida):
    """Une las tomas `idx` de un Plan a resolución nativa 9:16 (alto x alto*9/16) en `salida`, con el fps y
    el número EXACTO de cuadros de cada toma. Devuelve (ancho, alto, cuadros_esperados). Lo usan
    preparar_tomas.py y procesar_tomas.py (camino sin IA)."""
    nh = int(alto) // 2 * 2
    nw = round(nh * PROPORCION / 2) * 2
    entradas, fc, esperado = [], "", 0
    for k, i in enumerate(idx):
        t = plan.tomas[i]
        f = plan.archivo_video(i)
        w, h = dimensiones(f)
        n = plan.nf[i]
        esperado += n
        vel = plan.velocidad(i)  # 0.5 = cámara lenta: se leen dur*vel s del original y se estiran a dur
        entradas += ["-ss", f"{float(t['inicio']):.3f}", "-t", f"{float(t['dur']) * vel + 0.5:.3f}", "-i", str(f)]
        lento = f"setpts=PTS/{vel}," if vel != 1 else ""
        if vel != 1 and t.get("interpolar"):
            cuadros = f"minterpolate=fps={plan.fps}:mi_mode=mci,"
        else:
            cuadros = f"fps={plan.fps},"
        fc += (f"[{k}:v]{filtro_recorte_9x16(w, h, float(t.get('cx', 0.5)))}scale={nw}:{nh}:flags=lanczos,"
               f"{lento}{cuadros}setsar=1,trim=end_frame={n},setpts=PTS-STARTPTS[v{k}];")
    fc += "".join(f"[v{k}]" for k in range(len(idx))) + f"concat=n={len(idx)}:v=1:a=0[out]"
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg(*entradas, "-filter_complex", fc, "-map", "[out]", "-c:v", "libx264", "-crf", "10", "-preset", "slow",
           "-pix_fmt", "yuv420p", "-r", plan.fps, salida)
    real = contar_cuadros(salida)
    if real != esperado:
        error(f"el conteo de cuadros no coincide ({real} vs {esperado} esperados): alguna toma se pasa del final "
              "de su video. Revisa inicio/dur en tomas.json.")
    return nw, nh, esperado


def listar_videos(carpeta):
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        error(f"no existe la carpeta de videos: {carpeta}")
    vids = sorted(p for p in carpeta.iterdir() if p.suffix.lower() in EXTENSIONES_VIDEO)
    if not vids:
        error(f"no hay videos ({', '.join(EXTENSIONES_VIDEO)}) en {carpeta}")
    return vids


def filtro_recorte_9x16(w, h, cx=0.5):
    """Filtro `crop=...,` (con coma final) para llevar un video a 9:16; cadena vacía si ya lo es.
    Horizontales: recorta el ancho alrededor de `cx`. Más angostos que 9:16: recorta alto, centrado."""
    if abs(w / h - PROPORCION) < 0.005:
        return ""
    if w / h > PROPORCION:
        cw = int(h * PROPORCION) // 2 * 2
        x = int(min(max(cx * w - cw / 2, 0), w - cw))
        return f"crop={cw}:{h}:{x}:0,"
    ch = int(w / PROPORCION) // 2 * 2
    return f"crop={w}:{ch}:0:{(h - ch) // 2},"


def fuente(tamano, negrita=True):
    """Fuente TrueType para las hojas de revisión, con respaldos por sistema operativo."""
    from PIL import ImageFont
    nombres = (["arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "Helvetica.ttc"] if negrita
               else ["arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "Helvetica.ttc"])
    for n in nombres:
        try:
            return ImageFont.truetype(n, tamano)
        except OSError:
            continue
    try:
        return ImageFont.load_default(tamano)
    except TypeError:
        return ImageFont.load_default()


# ---------------------------------------------------------------------------------------------
# Plan: lectura y validación de tomas.json
# ---------------------------------------------------------------------------------------------
# Valores NEUTROS: si falta `estilo` o un campo, no se aplica ningún look.
ESTILO_NEUTRO = {"color": "ninguno", "estabilizar": False, "acercamiento": 0.0, "alternar": False,
                 "vineta": 0.0, "transiciones": "corte", "grano": 0}
COLORES = ("ninguno", "cine", "natural")
TIPOS_CAPA = ("texto", "logo", "motion", "cierre", "libre")
POSICIONES = ("zona_segura", "abajo", "centro", "libre")
TIPOS_TRANSICION = ("fundido_negro", "fundido_cruzado", "destello_blanco", "corte")
DUR_TRANSICION = {"fundido_negro": 0.27, "fundido_cruzado": 0.5, "destello_blanco": 0.2, "corte": 0.0}
CUADROS_AUTO = 4  # transiciones "auto": 4 cuadros de cada lado


def cuadro_de(segundos, fps):
    """Cuadro (entero) de un instante exacto, redondeando la mitad hacia arriba (7.5 -> 8, 22.5 -> 23)."""
    return math.floor(Fraction(segundos) * fps + Fraction(1, 2))


def _validar_color(valor, donde):
    if valor in COLORES or (isinstance(valor, str) and valor.startswith("lut:") and len(valor) > 4):
        return valor
    error(f"{donde}: color '{valor}' no válido. Usa {', '.join(COLORES)} o \"lut:ruta/archivo.cube\".")


def _numero(valor, minimo, maximo, donde):
    try:
        v = float(valor)
    except (TypeError, ValueError):
        error(f"{donde} debe ser un número, no '{valor}'")
    if not minimo <= v <= maximo:
        error(f"{donde} = {v} fuera de rango ({minimo} a {maximo})")
    return v


class Plan:
    """Lee tomas.json (tomas + estilo + capas), aplica valores neutros por defecto y calcula tiempos."""

    def __init__(self, ruta):
        self.ruta = Path(ruta).resolve()
        if not self.ruta.is_file():
            error(f"no existe {ruta}")
        try:
            d = json.loads(self.ruta.read_text(encoding="utf-8-sig"))  # tolera BOM (editores de Windows)
        except json.JSONDecodeError as e:
            error(f"{ruta} no es JSON válido: {e}")
        for viejo in ("textos", "cierre", "posicion_textos"):
            if viejo in d:
                error(f"'{viejo}' es del formato anterior: ahora los textos y el cierre van en la lista `capas` "
                      "(ver references/tomas-json.md)")
        self.datos = d
        self.base = self.ruta.parent
        self.fps = int(d.get("fps", 30))
        sal = d.get("salida", {})
        self.ancho, self.alto = int(sal.get("ancho", 1080)), int(sal.get("alto", 1920))
        self.videos = self.resolver(d.get("videos", "videos"))
        self._leer_estilo(d.get("estilo", {}))
        self._leer_tomas(d.get("tomas"))
        self._leer_capas(d.get("capas", []))
        self.marca = d.get("marca", {})

    # --- estilo -------------------------------------------------------------------------------
    def _leer_estilo(self, e):
        malos = set(e) - set(ESTILO_NEUTRO)
        if malos:
            error(f"estilo: campos desconocidos {sorted(malos)}. Válidos: {sorted(ESTILO_NEUTRO)}")
        s = {**ESTILO_NEUTRO, **e}
        s["color"] = _validar_color(s["color"], "estilo.color")
        s["estabilizar"] = bool(s["estabilizar"])
        s["acercamiento"] = _numero(s["acercamiento"], 0, 0.08, "estilo.acercamiento")
        s["alternar"] = bool(s["alternar"])
        s["vineta"] = _numero(s["vineta"], 0, 0.5, "estilo.vineta")
        s["grano"] = _numero(s["grano"], 0, 20, "estilo.grano")
        tr = s["transiciones"]
        if not (tr in ("corte", "auto") or isinstance(tr, list)):
            error("estilo.transiciones debe ser \"corte\", \"auto\" o una lista de transiciones")
        self.estilo = s

    # --- tomas --------------------------------------------------------------------------------
    def _leer_tomas(self, tomas):
        self.tomas = tomas or []
        if not self.tomas:
            error("tomas.json no tiene tomas")
        for i, t in enumerate(self.tomas):
            for campo in ("video", "inicio", "dur"):
                if campo not in t:
                    error(f"la toma {i} no tiene '{campo}'")
            if "velocidad" in t:
                _numero(t["velocidad"], 0.1, 4, f"tomas[{i}].velocidad")
            if "zoom" in t:
                _numero(t["zoom"], -0.08, 0.08, f"tomas[{i}].zoom")
            if "color" in t:
                _validar_color(t["color"], f"tomas[{i}].color")
        # Los INICIOS acumulados se redondean (no cada duración): 0.25 s a 30 fps son 7.5 cuadros y, redondeando
        # cada toma por separado, el error se acumularía y los cortes se saldrían del beat. Con esto cada corte
        # queda a ≤ medio cuadro de su tiempo exacto y el total es el redondeo de la suma.
        self.inicios = [cuadro_de(sum((Fraction(str(t["dur"])) for t in self.tomas[:i]), Fraction(0)), self.fps)
                        for i in range(len(self.tomas) + 1)]
        self.nf = [b - a for a, b in zip(self.inicios[:-1], self.inicios[1:])]
        self.total_cuadros = self.inicios[-1]
        for i, n in enumerate(self.nf):
            if n < 1:
                error(f"la toma {i} dura {self.tomas[i]['dur']} s: menos de 1 cuadro a {self.fps} fps")

    def estabilizar(self, k):
        return bool(self.tomas[k].get("estabilizar", self.estilo["estabilizar"]))

    def color(self, k):
        return self.tomas[k].get("color", self.estilo["color"])

    def velocidad(self, k):
        return float(self.tomas[k].get("velocidad", 1.0))

    def zoom(self, k):
        """(cantidad, 'in'|'out') del acercamiento de la toma k. Cantidad 0 = sin acercamiento.
        Por toma, `zoom` negativo aleja. Con `alternar`, las tomas impares se alejan."""
        z = float(self.tomas[k]["zoom"]) if "zoom" in self.tomas[k] else self.estilo["acercamiento"]
        if z < 0:
            return -z, "out"
        return z, ("out" if self.estilo["alternar"] and k % 2 == 1 else "in")

    # --- capas --------------------------------------------------------------------------------
    def _t(self, tok, rol, cid):
        """Convierte un tiempo de capa a segundos. Acepta: número; "toma:N" (inicio de la toma N en `desde`,
        fin de la toma N en `hasta`); "toma:N+" (en `hasta`: hasta el fin de las tomas); "fin", "fin+4", "fin-0.5"."""
        if isinstance(tok, (int, float)):
            return float(tok)
        s = str(tok).strip()
        m = re.fullmatch(r"toma:(\d+)(\+)?", s)
        if m:
            i = int(m.group(1))
            if not 0 <= i < len(self.tomas):
                error(f"capa '{cid}': '{s}' fuera de rango (hay {len(self.tomas)} tomas, base 0)")
            if rol == "desde":
                return self.tiempo(i)
            return self.dur_tomas if m.group(2) else self.tiempo(i + 1)
        m = re.fullmatch(r"fin([+-]\d+(?:\.\d+)?)?", s)
        if m:
            return self.dur_tomas + float(m.group(1) or 0)
        try:
            return float(s)
        except ValueError:
            error(f"capa '{cid}': tiempo '{tok}' no válido (usa segundos, \"toma:N\", \"toma:N+\" o \"fin+4\")")

    def _leer_capas(self, capas):
        self.capas, ids = [], set()
        for j, c in enumerate(capas):
            cid = c.get("id")
            if not isinstance(cid, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", cid):
                error(f"capas[{j}]: 'id' obligatorio, empieza con letra y solo letras, números, - o _ (recibí {cid!r})")
            if cid in ids:
                error(f"capas[{j}]: id '{cid}' repetido")
            ids.add(cid)
            tipo = c.get("tipo", "texto")
            if tipo not in TIPOS_CAPA:
                error(f"capa '{cid}': tipo '{tipo}' no válido. Usa {', '.join(TIPOS_CAPA)}")
            pos = c.get("posicion", "libre" if tipo in ("motion", "libre") else "zona_segura")
            if pos not in POSICIONES:
                error(f"capa '{cid}': posicion '{pos}' no válida. Usa {', '.join(POSICIONES)}")
            if "desde" not in c:
                error(f"capa '{cid}': falta 'desde'")
            hasta = c.get("hasta")
            if hasta is None:
                if isinstance(c["desde"], str) and c["desde"].startswith("toma:"):
                    hasta = c["desde"]
                else:
                    error(f"capa '{cid}': falta 'hasta'")
            ini, fin = self._t(c["desde"], "desde", cid), self._t(hasta, "hasta", cid)
            if fin <= ini:
                error(f"capa '{cid}': 'hasta' ({fin:.2f} s) debe ser mayor que 'desde' ({ini:.2f} s)")
            self.capas.append({"id": cid, "tipo": tipo, "ini": ini, "fin": fin, "posicion": pos,
                               "desde": c["desde"], "hasta": hasta,
                               "contenido": c.get("contenido", {}), "nota": c.get("nota", "")})

    # --- tiempos ------------------------------------------------------------------------------
    def resolver(self, ruta):
        """Ruta relativa a la carpeta de tomas.json (las absolutas se respetan)."""
        p = Path(ruta)
        return p if p.is_absolute() else (self.base / p).resolve()

    def archivo_video(self, i):
        p = self.videos / self.tomas[i]["video"]
        if not p.is_file():
            error(f"la toma {i} apunta a '{self.tomas[i]['video']}', que no está en {self.videos}")
        return p

    def tiempo(self, i):
        """Segundo (en el reel) donde empieza la toma i; i == len(tomas) da el fin de las tomas."""
        return self.inicios[i] / self.fps

    @property
    def dur_tomas(self):
        return self.total_cuadros / self.fps

    @property
    def dur_total(self):
        """Suma de las tomas, o más si alguna capa se extiende después de la última toma."""
        return max([self.dur_tomas] + [c["fin"] for c in self.capas])

    @property
    def cuadros_extension(self):
        """Cuadros que se agregan al fondo (última toma congelada) para cubrir lo que las capas se extienden."""
        return max(0, round((self.dur_total - self.dur_tomas) * self.fps))

    def transiciones(self):
        """Lista de transiciones resueltas a cuadros: dict(frame, tipo, h, n).
        h = cuadros a cada lado (fundidos/destello); n = cuadros del disolvente (fundido_cruzado).
        "auto": fundido a negro al inicio de la 1.ª, 3.ª, 5.ª... capa de texto anclada a una toma (sin contar la
        toma 0) y de la última."""
        tr = self.estilo["transiciones"]
        if tr == "corte":
            return []
        if tr == "auto":
            anclas = sorted({int(m.group(1)) for c in self.capas if c["tipo"] == "texto"
                             for m in [re.fullmatch(r"toma:(\d+)\+?", str(c["desde"]))] if m and int(m.group(1)) >= 1})
            elegidas = {a for k, a in enumerate(anclas) if k % 2 == 0}
            if anclas:
                elegidas.add(anclas[-1])
            return [{"frame": self.inicios[a], "tipo": "fundido_negro", "h": CUADROS_AUTO, "n": 0}
                    for a in sorted(elegidas)]
        res = []
        for j, t in enumerate(tr):
            tipo = t.get("tipo", "fundido_negro")
            if tipo not in TIPOS_TRANSICION:
                error(f"transiciones[{j}]: tipo '{tipo}' no válido. Usa {', '.join(TIPOS_TRANSICION)}")
            i = t.get("antes_de_toma")
            if not isinstance(i, int) or not 1 <= i < len(self.tomas):
                error(f"transiciones[{j}]: 'antes_de_toma' debe ser un entero de 1 a {len(self.tomas) - 1}")
            if tipo == "corte":
                continue
            dur = _numero(t.get("dur", DUR_TRANSICION[tipo]), 0.05, 3, f"transiciones[{j}].dur")
            res.append({"frame": self.inicios[i], "tipo": tipo, "h": max(1, round(dur * self.fps / 2)),
                        "n": max(2, round(dur * self.fps))})
        return sorted(res, key=lambda r: r["frame"])

    def indices(self, solo):
        """Convierte '3,7' en [3, 7] (base 0, ascendente); None = todas."""
        if solo in (None, ""):
            return list(range(len(self.tomas)))
        try:
            idx = sorted({int(x) for x in str(solo).split(",") if x.strip() != ""})
        except ValueError:
            error("--solo debe ser una lista de enteros, por ejemplo 3,7")
        malos = [i for i in idx if not 0 <= i < len(self.tomas)]
        if malos:
            error(f"--solo trae índices fuera de rango: {malos} (hay {len(self.tomas)} tomas, base 0)")
        return idx


# ---------------------------------------------------------------------------------------------
# Métricas por cuadro (las usan analizar_cuadros.py y afinar_toma.py)
# ---------------------------------------------------------------------------------------------
def metricas_video(ruta, t0=None, dur=None):
    """Lee el video a 30 fps en gris y devuelve una lista de dicts por cuadro:
    nitidez (varianza del Laplaciano, zona central), movimiento de cámara (correlación de fase),
    sacudida (cambio de movimiento) y exposición. Si el video es horizontal mide solo la franja 9:16."""
    import cv2
    import numpy as np
    w, h = dimensiones(ruta)
    horiz = w > h
    cmd = ["ffmpeg", "-v", "error"]
    if t0 is not None:
        cmd += ["-ss", f"{t0:.3f}"]
    cmd += ["-i", str(ruta)]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-an", "-vf", "fps=30,format=gray", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=w * h * 4)
    if horiz:
        cw = int(h * PROPORCION)
        x0 = (w - cw) // 2
        ww = cw
    else:
        x0, ww = 0, w
    hh = h
    cy0, cy1, cx0, cx1 = hh // 6, hh * 5 // 6, ww // 8, ww * 7 // 8
    win2d = cv2.createHanningWindow((ww // 2, hh // 2), cv2.CV_32F)
    filas = []
    base_t = t0 or 0.0
    try:
        _leer_cuadros(p, w, h, x0, ww, hh, cy0, cy1, cx0, cx1, win2d, filas, base_t, horiz, cv2, np)
    finally:
        # nunca dejar ffmpeg vivo ni su código de salida colgando del nuestro
        if p.poll() is None:
            p.kill()
        p.stdout.close()
        p.wait()
    return filas


def _leer_cuadros(p, w, h, x0, ww, hh, cy0, cy1, cx0, cx1, win2d, filas, base_t, horiz, cv2, np):
    prev_small, prev_m, k = None, np.zeros(2), 0
    while True:
        b = p.stdout.read(w * h)
        if len(b) < w * h:
            break
        fr = np.frombuffer(b, np.uint8).reshape(h, w)[:, x0:x0 + ww]
        small = cv2.resize(fr, (ww // 2, hh // 2)).astype(np.float32)
        sharp = cv2.Laplacian(fr[cy0:cy1, cx0:cx1], cv2.CV_64F).var()
        if prev_small is not None:
            (dx, dy), _ = cv2.phaseCorrelate(prev_small, small, win2d)
            m = np.array([dx, dy]) * 2
        else:
            m = np.zeros(2)
        jerk = float(np.hypot(*(m - prev_m)))
        prev_m, prev_small = m, small
        filas.append(dict(frame=k, t=round(base_t + k / 30, 3), horiz=int(horiz), sharp=round(float(sharp), 1),
                          motion=round(float(np.hypot(*m)), 2), jerk=round(jerk, 2), mean=round(float(fr.mean()), 1),
                          clip_hi=round(float((fr > 245).mean() * 100), 2), clip_lo=round(float((fr < 10).mean() * 100), 2)))
        k += 1


def puntaje_ventana(sh, je, mo, me, hi, horiz):
    """Puntaje de una ventana (arreglos numpy ya recortados; `sh` normalizada por el percentil 90 global).
    Premia nitidez media y mínima; castiga sacudida, movimiento, poca luz, quemados y horizontales."""
    import numpy as np
    score = (0.6 * sh.mean() + 0.4 * np.percentile(sh, 10)
             - 0.05 * je.mean() - 0.015 * mo.mean()
             - 0.5 * max(0, 60 - me.mean()) / 60 - 0.02 * hi.mean())
    return score * 0.6 if horiz else score
