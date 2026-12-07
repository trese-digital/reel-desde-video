"""Genera el ESQUELETO del proyecto Hyperframes a partir de tomas.json: una sub-composición por capa.

No lleva diseño: crea el proyecto (si no existe), copia fondo, música y logos a assets/, y escribe
index.html (fondo + audio + un anfitrión por capa) y compositions/<id>.html por cada capa de `capas`,
con los tiempos YA calculados, el contenido como texto plano y un timeline GSAP vacío. El diseño
(tipografía, color, motion graphics) lo pones tú dentro de los comentarios "DISEÑA AQUÍ"
(ver references/motion-graphics.md), o copias ahí una plantilla propia.

Uso: python generar_hyperframes.py <tomas.json> <carpeta_proyecto> [--fondo ruta/fondo.mp4]
  El fondo se busca por defecto en <carpeta de tomas.json>/assets/fondo.mp4.
"""
import argparse
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

from _comun import Plan, duracion, error

PLANTILLAS = Path(__file__).resolve().parent.parent / "plantilla-hyperframes"

# Posición inicial del contenedor de cada capa (solo un punto de partida; tu diseño manda)
POSICIONES_CSS = {
    # columna x 120-780: cabe en la zona segura de hyperframes check (ver references/diseno-textos.md)
    "zona_segura": "left: 120px; width: 660px; top: 480px;",
    "abajo": "left: 120px; width: 660px; top: 1300px;",   # fuera de la zona segura por diseño
    "centro": "left: 120px; width: 660px; top: 780px;",
    "libre": "left: 0; top: 0; width: {ancho}px; height: {alto}px;",
}


def esc(t):
    return html.escape(str(t), quote=False)


def t2(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


def rellenar(plantilla, valores):
    texto = (PLANTILLAS / plantilla).read_text(encoding="utf-8")
    faltan = set(re.findall(r"\{\{([A-Z_]+)\}\}", texto)) - set(valores)
    if faltan:
        error(f"la plantilla {plantilla} tiene marcadores sin valor: {sorted(faltan)}")
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: str(valores[m.group(1)]), texto)


def copiar(origen, destino):
    destino.parent.mkdir(parents=True, exist_ok=True)
    if origen.resolve() != destino.resolve():
        shutil.copy2(origen, destino)


def crear_proyecto(carpeta):
    if (carpeta / "hyperframes.json").is_file():
        return
    npx = shutil.which("npx")
    if not npx:
        error("no encuentro npx (instala Node 18+)")
    print("Creando proyecto Hyperframes (npx hyperframes init)...", flush=True)
    r = subprocess.run([npx, "hyperframes", "init", str(carpeta), "--skip-skills", "--skill=reel-desde-video",
                        "--resolution", "portrait", "--non-interactive", "--example", "blank"],
                       capture_output=True, text=True)
    if r.returncode != 0 or not (carpeta / "hyperframes.json").is_file():
        error("hyperframes init falló:\n" + (r.stdout + r.stderr)[-1500:])


def contenido_html(plan, capa, assets):
    """Convierte el `contenido` libre de una capa en HTML plano. Devuelve (html, variables, logos_copiados).
    - claves que empiezan con 'logo' y apuntan a un archivo existente -> <img> (y se copia a assets/)
    - texto -> <p data-campo="clave"> (y variable de composición si la clave es un identificador)
    - lista -> un <p> por elemento; otros datos -> JSON en un <p>."""
    partes, variables, logos = [], [], []
    cid = capa["id"]
    for clave, val in capa["contenido"].items():
        k = esc(clave)
        if clave.startswith("logo") and isinstance(val, str):
            p = plan.resolver(val)
            if p.is_file():
                copiar(p, assets / p.name)
                logos.append(p.name)
                partes.append(f'      <img id="{cid}-{k}" data-campo="{k}" src="assets/{p.name}" alt="{k}" />')
                continue
            print(f"aviso: capa '{cid}': {clave} apunta a {val}, que no existe; se omite")
            continue
        if isinstance(val, str):
            var = ""
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", clave):
                variables.append({"id": clave, "type": "string", "label": clave, "default": val})
                var = f' data-var-text="{k}"'
            partes.append(f'      <p data-campo="{k}"{var}>{esc(val)}</p>')
        elif isinstance(val, list):
            partes.extend(f'      <p data-campo="{k}">{esc(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))}</p>'
                          for x in val)
        elif isinstance(val, (int, float)) and not isinstance(val, bool):
            partes.append(f'      <p data-campo="{k}">{esc(val)}</p>')
        else:
            partes.append(f'      <p data-campo="{k}">{esc(json.dumps(val, ensure_ascii=False))}</p>')
    return "\n".join(partes) or "      <!-- esta capa no tiene `contenido` en tomas.json -->", variables, logos


def main():
    ap = argparse.ArgumentParser(description="Genera el esqueleto Hyperframes (una sub-composición por capa) con los tiempos de tomas.json.")
    ap.add_argument("tomas")
    ap.add_argument("carpeta_proyecto")
    ap.add_argument("--fondo", help="ruta del fondo.mp4 (por defecto <carpeta de tomas.json>/assets/fondo.mp4)")
    a = ap.parse_args()

    plan = Plan(a.tomas)
    proy = Path(a.carpeta_proyecto).resolve()
    fondo = Path(a.fondo).resolve() if a.fondo else plan.resolver("assets/fondo.mp4")
    if not fondo.is_file():
        error(f"no encuentro el fondo en {fondo}. Corre procesar_tomas.py primero (o pasa --fondo).")
    # el fondo debe cubrir tomas + extensión de las capas; si es una versión vieja, se usa su duración real
    dur_fondo = duracion(fondo)
    if dur_fondo < plan.dur_total - 0.2:
        print(f"AVISO: el fondo dura {dur_fondo:.2f} s y el reel {plan.dur_total:.2f} s: el final quedaría sobre negro. "
              "Vuelve a correr procesar_tomas.py (extiende el fondo con la última toma).")
    crear_proyecto(proy)
    assets = proy / "assets"
    copiar(fondo, assets / "fondo.mp4")
    (proy / "compositions").mkdir(exist_ok=True)

    # música
    audio = ""
    musica = plan.datos.get("musica")
    if musica:
        m = plan.resolver(musica)
        if not m.is_file():
            error(f"la música '{musica}' no existe")
        copiar(m, assets / f"musica{m.suffix.lower()}")
        audio = (f'      <audio\n        id="musica"\n        class="clip"\n        src="assets/musica{m.suffix.lower()}"\n'
                 f'        data-start="0"\n        data-duration="{t2(plan.dur_total)}"\n'
                 f'        data-track-index="{len(plan.capas) + 1}"\n'
                 f'        data-volume="1"\n        data-fade-out="0.9"\n      ></audio>')

    ancho, alto = plan.ancho, plan.alto
    tiempos = "\n".join(f"    //   #{c['id']} [{c['tipo']}]: {t2(c['ini'])} - {t2(c['fin'])} s" for c in plan.capas) \
        or "    //   (sin capas)"

    # una sub-composición por capa
    hosts, estilos, logos_total, contactos = [], [], [], []
    for j, c in enumerate(plan.capas):
        cid = c["id"]
        cuerpo, variables, logos = contenido_html(plan, c, assets)
        logos_total += logos
        if "contacto" in c["contenido"]:
            contactos.append((cid, str(c["contenido"]["contacto"])))
        attr = (f' data-composition-variables="{html.escape(json.dumps(variables, ensure_ascii=False), quote=True)}"'
                if variables else "")
        css = POSICIONES_CSS[c["posicion"]].format(ancho=ancho, alto=alto)
        (proy / "compositions" / f"{cid}.html").write_text(rellenar("capa.html", {
            "ID": cid, "TIPO": c["tipo"], "INI": t2(c["ini"]), "FIN": t2(c["fin"]), "DUR": t2(c["fin"] - c["ini"]),
            "POSICION": c["posicion"], "POSICION_CSS": css, "ANCHO": ancho, "ALTO": alto,
            "VARIABLES_ATTR": attr, "CONTENIDO": cuerpo, "TIEMPOS": tiempos}), encoding="utf-8")
        nota = f"      <!-- {esc(c['nota'])} -->\n" if c["nota"] else ""
        hosts.append(f'{nota}      <div\n        id="{cid}"\n        class="clip"\n        data-composition-id="{cid}"\n'
                     f'        data-composition-src="compositions/{cid}.html"\n        data-start="{t2(c["ini"])}"\n'
                     f'        data-duration="{t2(c["fin"] - c["ini"])}"\n        data-track-index="{j + 1}"\n'
                     f'        data-track-kind="graphics"\n        data-width="{ancho}"\n        data-height="{alto}"\n      ></div>')
        estilos.append(f"      #{cid} {{\n        z-index: {j + 2};\n      }}")

    (proy / "index.html").write_text(rellenar("index.html", {
        "ANCHO": ancho, "ALTO": alto, "DUR_TOTAL": t2(plan.dur_total), "DUR_FONDO": t2(min(plan.dur_total, dur_fondo)),
        "AUDIO": audio, "CAPAS": "\n".join(hosts), "ESTILOS_CAPAS": "\n".join(estilos)}), encoding="utf-8")

    print(f"Proyecto listo en {proy}")
    print(f"  {len(plan.capas)} sub-composiciones en compositions/ (una por capa)")
    print(f"  DURACIÓN TOTAL {plan.dur_total:.2f} s = tomas {plan.dur_tomas:.2f} s + "
          f"{plan.dur_total - plan.dur_tomas:.2f} s que las capas se extienden después de la última toma")
    for c in plan.capas:
        print(f"    {c['id']:<14} [{c['tipo']}] {c['ini']:.2f} - {c['fin']:.2f} s")
    pendientes = []
    if not musica:
        pendientes.append("música: sin 'musica' en tomas.json, el reel sale mudo")
    if any(c["tipo"] in ("logo", "cierre") for c in plan.capas) and not logos_total:
        pendientes.append("logo: ninguna capa tiene logo (usa el nombre como texto; no inventes un logo)")
    for cid, valor in contactos:
        if not re.search(r"\d", valor):
            pendientes.append(f"contacto (capa {cid}): sin número, texto genérico")
    if pendientes:
        print("Pendientes para la entrega:\n  - " + "\n  - ".join(pendientes))
    print("Siguiente: diseña en compositions/*.html (DISEÑA AQUÍ), luego `npx hyperframes check --json` y snapshot.")


if __name__ == "__main__":
    main()
