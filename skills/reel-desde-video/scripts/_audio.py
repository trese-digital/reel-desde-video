"""Análisis de pulso (BPM, fase, beats) compartido por beat.py y desmenuzar_referencia.py.

No se ejecuta solo. Método: envolvente de onsets (flujo espectral) + autocorrelación con preferencia por tempos
cercanos a 120 BPM; la fase es la rejilla de beats que más energía de onsets reúne. Solo numpy + ffmpeg.
"""
import subprocess

import numpy as np

HOP = 256
VENTANA = 1024


def leer_audio(ruta, sr=22050):
    """Audio mono como float32 a `sr` Hz (vía ffmpeg). Devuelve (muestras, sr)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True)
    return np.frombuffer(r.stdout, np.float32), sr


def envolvente_onsets(x, sr, hop=HOP, n=VENTANA):
    """(envolvente, cuadros_por_segundo, desfase_s). El valor i corresponde al instante i/cps + desfase_s
    (el centro de la ventana de análisis), que es cuando suena el golpe que lo causó."""
    ventana = np.hanning(n)
    marcos = 1 + (len(x) - n) // hop
    mags = np.empty((marcos, n // 2 + 1), np.float32)
    for i in range(marcos):
        mags[i] = np.abs(np.fft.rfft(x[i * hop:i * hop + n] * ventana))
    lm = np.log1p(mags * 10)
    flujo = np.maximum(0, np.diff(lm, axis=0)).sum(axis=1)
    flujo = np.concatenate([[0], flujo])
    flujo = flujo - np.convolve(flujo, np.ones(21) / 21, mode="same")
    return np.maximum(flujo, 0), sr / hop, (n / 2) / sr


def analizar_pulso(x, sr):
    """Estima el pulso. Devuelve dict con bpm, confianza (0-1), periodo (s) y fase (s, primer beat dentro de
    [0, periodo)); o {"bpm": None, "nota": ...} si no hay audio útil."""
    if len(x) < sr * 2 or float(np.std(x)) < 1e-4:
        return {"bpm": None, "nota": "sin audio útil"}
    env, cps, desfase = envolvente_onsets(x, sr)
    if env.max() <= 0:
        return {"bpm": None, "nota": "sin pulso detectable"}
    e = env - env.mean()
    acf = np.correlate(e, e, mode="full")[len(e) - 1:]
    acf = acf / (acf[0] or 1.0)
    lags = np.arange(int(cps * 60 / 200), int(cps * 60 / 60) + 1)
    bpms = 60 * cps / lags
    prior = np.exp(-0.5 * (np.log2(bpms / 120.0) / 0.9) ** 2)  # prefiere tempos cercanos a 120
    k = int(np.argmax(acf[lags] * prior))
    lag = float(lags[k])
    if 0 < k < len(lags) - 1:  # refinamiento parabólico
        y0, y1, y2 = acf[lags[k - 1]], acf[lags[k]], acf[lags[k + 1]]
        den = y0 - 2 * y1 + y2
        if den != 0:
            lag += 0.5 * (y0 - y2) / den
    bpm = 60 * cps / lag
    T = 60.0 / bpm
    # fase: la rejilla p + kT que más energía de onsets reúne (con vecinos ±1 cuadro para tolerar el redondeo)
    suav = np.convolve(env, [0.5, 1.0, 0.5], mode="same")
    mejor, fase = -1.0, 0.0
    for p in np.arange(0, T, 0.005):
        t = np.arange(p, len(env) / cps, T)
        idx = np.round((t - desfase) * cps).astype(int)
        idx = idx[(idx >= 0) & (idx < len(env))]
        s = float(suav[idx].sum()) / max(len(idx), 1)
        if s > mejor:
            mejor, fase = s, float(p)
    return {"bpm": round(float(bpm), 2), "confianza": round(float(acf[lags[k]]), 2), "periodo": round(T, 4),
            "fase": round(fase, 3)}


def tiempos_beat(fase, periodo, duracion):
    """Tiempos (s) de los beats desde `fase` hasta `duracion`."""
    return [round(float(t), 3) for t in np.arange(fase, duracion, periodo)]


def evaluar_cortes(cortes, bpm, fase):
    """¿Los cortes caen en el beat o en el medio beat? Prueba cada rejilla contra el azar."""
    if len(cortes) < 3:
        return {"veredicto": "n/d (menos de 3 cortes)"}
    T = 60.0 / bpm
    mejor_r = None
    for nombre, paso in (("beat", T), ("medio beat", T / 2)):
        tol = min(0.06, 0.15 * paso)
        dev = [abs((c - fase + paso / 2) % paso - paso / 2) for c in cortes]  # distancia a la rejilla
        en = sum(1 for d in dev if d <= tol)
        azar, frac = 2 * tol / paso, en / len(cortes)
        r = {"rejilla": nombre, "en_beat": en, "total": len(cortes), "fraccion": round(frac, 2),
             "tolerancia_ms": int(tol * 1000), "azar": round(float(azar), 2),
             "veredicto": "sí" if frac >= 0.6 and frac >= azar + 0.25 else "no"}
        if mejor_r is None or (frac - azar) > (mejor_r["fraccion"] - mejor_r["azar"]):
            mejor_r = r
    return mejor_r


def estimar_bpm(x, sr, cortes):
    """Pulso + evaluación de cortes (lo usa desmenuzar_referencia.py)."""
    res = analizar_pulso(x, sr)
    if res.get("bpm"):
        res["cortes_en_beat"] = evaluar_cortes(cortes, res["bpm"], res["fase"])
    return res
