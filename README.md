# reel-desde-video

Skill de Claude Code que convierte videos grabados con celular (incluso los comprimidos por WhatsApp) en un reel vertical 9:16 para Instagram, TikTok o Shorts:

- elige las mejores tomas **midiendo cada cuadro** (nitidez, sacudida, exposición);
- aplica **el look que tú configures** en `tomas.json` (color, estabilización, acercamiento, viñeta, cámara lenta, transiciones, grano); sin configuración, todo es neutro;
- opcionalmente las escala con IA (Higgsfield / Topaz) y genera música;
- **replica un reel de referencia:** le pasas un link o un video de ejemplo, lo descompone en una receta (cortes, ritmo, BPM, color, movimiento, texto) y lo rehace con tu material (se copia el formato y la técnica, nunca su contenido);
- arma el **esqueleto** de tus **capas** (textos, motion graphics, logo, cierre) en Hyperframes, una sub-composición por capa con los tiempos ya calculados; el diseño de cada capa con la identidad de la marca es obligatorio antes de entregar;
- exporta en alta calidad bajo un tamaño máximo, con audio a -14 LUFS y una copia ligera para celular.

## Requisitos

- Python 3.10 o superior.
- `ffmpeg` y `ffprobe` en el PATH, con `libx264`, `vidstab` y `loudnorm`.
- Node 18 o superior (para `npx hyperframes`).
- `curl` (solo para subir a Higgsfield) y `yt-dlp` (solo para analizar una referencia por URL: `pip install yt-dlp`).

## Instalación

**Claude Code (plugin, recomendado):**

```
/plugin marketplace add trese-digital/reel-desde-video
/plugin install reel-desde-video@trese-skills
```

**Manual:** copia `skills/reel-desde-video/` a `~/.claude/skills/` (para todos tus proyectos) o a `.claude/skills/` de un proyecto.

**claude.ai:** comprime la carpeta `skills/reel-desde-video/` en un .zip y súbela en *Customize > Skills* (requiere ejecución de código activada). Ahí los scripts corren en el sandbox de claude.ai, que debe tener ffmpeg.

Después instala las dependencias de Python:

```
pip install -r skills/reel-desde-video/requirements.txt
```

## Uso rápido

Trabaja en una carpeta de proyecto con `videos/` (originales sin tocar). Claude Code activa la skill al pedirle "hazme un reel con estos videos"; los comandos que ejecuta son (rutas relativas a `skills/reel-desde-video/`):

```
python scripts/desmenuzar_referencia.py <url|ejemplo.mp4> referencia/   # (opcional) receta de un reel de referencia
python scripts/analizar_cuadros.py videos analisis            # mide y rankea ventanas
python scripts/hojas_revision.py videos analisis --top 33     # hojas para revisar a ojo
python scripts/afinar_toma.py videos/entrada.mp4 60 90 --dur 2   # afina una toma
# escribe tomas.json: tomas + estilo + capas (ver references/tomas-json.md y ejemplos/tomas.ejemplo.json)
python scripts/beat.py musica.mp3 --cortes 16 --cada 0.5      # BPM, fase y duraciones de toma al beat
python scripts/duracion.py tomas.json --objetivo 20           # duración total del reel (y en cuadros)
python scripts/procesar_tomas.py tomas.json assets/fondo.mp4  # aplica el estilo; sin IA prepara las tomas solo
python scripts/separar_logo.py logo.jpg assets                # sin logo: usa contenido.nombre en la capa de cierre
python scripts/generar_hyperframes.py tomas.json proyecto-hf  # una sub-composición por capa (esqueleto)
cd proyecto-hf && npx hyperframes check --json
npx hyperframes render -q delivery -o renders/raw.mp4 > render.log 2>&1   # sin canalizar a tail/head
python ../scripts/exportar.py renders/raw.mp4 ../salida/reel.mp4 --mb 100 --tomas ../tomas.json
```

Para escalar con IA (opcional): `preparar_tomas.py tomas.json salida/nativo.mp4`, escalar el resultado y pasarlo como entrada: `procesar_tomas.py tomas.json salida/escalado.mp4 assets/fondo.mp4`. Si cambian pocas tomas, `preparar_tomas.py --solo 3,7` y `empalmar.py` evitan repetir el escalado completo. Más detalle en `SKILL.md` y `references/`.

## Qué incluye

Todo vive en `skills/reel-desde-video/`:

| Carpeta | Contenido |
|---|---|
| `SKILL.md` | Flujo, decisiones y gotchas que lee Claude |
| `scripts/` | Los 13 scripts (Python puro + ffmpeg; funcionan en Windows, macOS y Linux) |
| `plantilla-hyperframes/` | Esqueleto HTML con marcadores que llena `generar_hyperframes.py` (index y una capa) |
| `references/` | Formato de `tomas.json`, estilos y transiciones, motion graphics, legibilidad de texto, replicar una referencia, criterios de tomas, flujo con Higgsfield |
| `ejemplos/` | `tomas.ejemplo.json` |

## Créditos y licencias de dependencias

- [FFmpeg](https://ffmpeg.org) (LGPL/GPL según la compilación) y su filtro `vidstab` (GPL).
- [OpenCV](https://opencv.org) (Apache 2.0), [NumPy](https://numpy.org) y [Pillow](https://python-pillow.org) (licencias permisivas).
- [Hyperframes](https://hyperframes.heygen.com) de HeyGen para componer y renderizar los textos: revisa sus términos de uso antes de publicar o comercializar.
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) (opcional, Unlicense) para descargar un reel de referencia público: úsalo solo con contenido que puedas analizar y respeta los términos de la plataforma; la referencia es solo para analizar y no se redistribuye.
- [Higgsfield](https://higgsfield.ai) (opcional) para escalado con IA y música: servicio de terceros con cuenta y créditos propios; revisa sus términos.
- GSAP (cargado por Hyperframes desde CDN): revisa su licencia.

Esta skill no incluye material de terceros.

## Autor y licencia

Trese Digital. Licencia MIT (ver `LICENSE`).
