# Cambios

Formato: [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/). Versionado semántico: sube `version` en `.claude-plugin/plugin.json` en cada publicación o quienes ya la instalaron no reciben el cambio.

## [Sin publicar]

### Pendientes (fricciones de una prueba de punta a punta replicando una referencia; aún no corregidas)
- El detector de cortes no ve todos los cortes de un gancho con planos muy rápidos (un "corte" puede contener 3 planos); bajar el umbral o agregar un segundo pase por diferencia de histograma. `hoja_densa_N.jpg` puede salir con un solo cuadro (negro, al final del video): omitir hojas de un cuadro y no muestrear el último.
- `referencias.md` no describe la variante de **palabras que se acumulan** (se apilan en columna en lugar de reemplazarse); agregarla al patrón 1 con su receta en Hyperframes.
- No hay serif condensada empaquetada; documentar el patrón "condensar con `scaleX` + contenedor ensanchado" (la máscara `overflow:hidden` recorta antes del escalado) y listar las fuentes empaquetadas completas en `motion-graphics.md`.
- Un velo que entra y sale con dos `fromTo` dispara el aviso de lint `gsap_repeated_fromto_without_baseline`: documentar `immediateRender: false` en los `fromTo` posteriores.
- El paso 5 suena a esperar la elección del usuario; falta el camino sin interacción (por ejemplo subagentes): proponer y usar `natural` por omisión.
- Duplicados solo por hash exacto: un video reenviado por WhatsApp se recomprime y no coincide; agregar huella perceptual.
- Paso 2 sin comando para la hoja de contacto por video (16 cuadros); sugerido `hojas_revision.py --por-video`.
- `hojas_revision.py --tomas` sobrescribe `hoja1.jpg`… del ranking y exige `ventanas.csv` en esa carpeta; nombrar las hojas de tomas aparte.
- Contradicción de tamaño del kicker: `motion-graphics.md` dice 28 px y `diseno-textos.md` pide texto auxiliar de al menos 30 px.
- `referencias.md` dice que la referencia no se guarda en la entrega, pero `receta.json` y las hojas contienen cuadros del reel ajeno: aclarar que son material de trabajo interno que no se manda al cliente.
- `exportar.py` alarga el audio ~0.1 s respecto al video (se nota en bucle): usar `-shortest` o recortar el audio a la duración del video.
- En Windows, sin `PYTHONIOENCODING=utf-8` la consola imprime los acentos rotos (cosmético).
- `musica_inicio` en `tomas.json` para desfasar la música y alinear el primer golpe con el primer corte.

## [0.2.1] - 2026-12-07

### Corregido
- `description` del frontmatter de `SKILL.md` entre comillas: contenía `: ` y un parser YAML estricto (otros agentes, skills.sh) lo rechazaba aunque Claude Code lo tolera.
- `.gitattributes` con `eol=lf`: en Windows con `core.autocrlf=true` el checkout dejaba CRLF y el frontmatter no se leía.

## [0.2.0] - 2026-12-07

### Agregado
- `scripts/beat.py`: mide el BPM, la confianza, la **fase** (primer beat, en segundos) y los tiempos de beat de la música del usuario, en un resumen legible o en JSON (`--json`, `--salida`). Con `--cortes N --cada K` sugiere N tomas de K beats con los cortes sobre la rejilla y las `dur` ya en cuadros exactos. El análisis vive en `_audio.py`, que también usa `desmenuzar_referencia.py` (sin duplicar código); la fase compensa el desfase de la ventana de análisis.

### Corregido
- **Desfase por redondeo de cuadros:** las duraciones se convertían a cuadros toma por toma, así que tomas de 0.25 s a 30 fps (7.5 cuadros) alargaban el reel y sacaban los cortes del beat. Ahora se redondean los **inicios acumulados** (`round(suma de duraciones × fps)`, mitad hacia arriba): 16 tomas de 0.25 s miden exactamente 4.000 s (120 cuadros, repartidos 8/7) y cada corte queda a ≤ medio cuadro de su tiempo exacto. `duracion.py` reporta la duración final en cuadros y avisa de tomas de menos de 3 cuadros.
- **Zona segura vs `hyperframes check`:** la skill decía "y 168-1330, márgenes de 136 px" y el check marcaba el riel derecho de TikTok. Ahora hay **una sola regla**, la intersección de TikTok, Reels y Shorts que mide el check en 1080×1920: texto entre y 288 y 1248, x ≥ 120, borde derecho ≤ 780 si toca la franja y 840-1260 (≤ 888 si queda arriba). Se documenta cuándo se acepta un aviso `outside_safe_zone` (decorativo o titular grande centrado que se pasa < 48 px, marcado con `data-layout-allow-safe-zone` y anotado en la entrega) y los contenedores del esqueleto (`zona_segura`, `centro`) pasan a la columna x 120-780.

## [0.1.0] - 2026-12-07

### Agregado
- Primera versión pública.
- Análisis cuadro por cuadro (nitidez, sacudida, movimiento, exposición) y ranking de ventanas; avisos de baja resolución.
- Hojas de revisión visual (etiquetadas con el nombre de archivo), afinado de tomas y `tomas.json` como fuente única de decisiones.
- **El look se configura, no viene fijo:** bloque `estilo` con `color` (`ninguno`, `cine`, `natural`, `lut:archivo.cube`), `estabilizar`, `acercamiento`/`alternar`, `vineta`, `transiciones` (`corte`, `auto` o lista con `fundido_negro`, `fundido_cruzado`, `destello_blanco`) y `grano`. Sin `estilo`, todo es neutro. Por toma: `velocidad` (cámara lenta con `setpts`, `interpolar` con `minterpolate`), `zoom`, `color` y `estabilizar` propios. Guía en `references/estilos.md`.
- **Capas libres** (`capas`) en lugar de una estructura fija: cada capa (`texto`, `logo`, `motion`, `cierre`, `libre`) lleva `id`, `desde`/`hasta` (segundos, `toma:N`, `toma:N+`, `fin±s`), `contenido` libre y `posicion`. `generar_hyperframes.py` crea una sub-composición por capa con los tiempos calculados y sin diseño.
- `references/motion-graphics.md`: cómo diseñar motion graphics con la identidad de cada marca (insumos, catálogo de ideas, reglas del contrato de Hyperframes, revisión por capa). `references/diseno-textos.md` queda enfocado en legibilidad.
- **Replicar un reel de referencia:** `desmenuzar_referencia.py <url|archivo.mp4>` descarga (yt-dlp, sin parámetros de rastreo) y mide cortes (detección de escena de ffmpeg), ritmo, BPM (onsets + autocorrelación) y si los cortes caen en el beat, color y movimiento de cámara por toma y pistas de texto; escribe `receta.json` y hojas de revisión (un cuadro por toma y una hoja densa cada ~0.33 s). `references/referencias.md` explica cómo convertir la receta en `tomas.json`, qué no se puede imitar y los límites éticos (se copia el formato, no el contenido).
- **Diseño obligatorio de las capas:** estándar mínimo en forma de lista de verificación (2 niveles tipográficos, máximo 2 familias, paleta de 2-3 colores, velo, entrada con máscara y salida limpia, zona segura, nada genérico); sin diseño no se renderiza la entrega. `motion-graphics.md` suma patrones resueltos de un caso real y la regla de animar solo `transform` y `opacity` (Hyperframes marca error animar `letterSpacing` o propiedades de layout).
- Escalado con IA opcional (Higgsfield/Topaz) con empalme de tomas sueltas.
- Exportación con audio a -14 LUFS, tope de bitrate (`--mbps-max`, 16 por defecto), grano según `estilo.grano` y copia para celular.
- `duracion.py`: duración total del reel (tomas + lo que las capas se extienden) y cómo llegar a un objetivo.
- Revisión obligatoria de marcas ajenas, menús/precios de otros y caras en cada toma elegida; lista de pendientes en la entrega.

### Corregido (tras pruebas con material de otro negocio)
- `procesar_tomas.py` funciona sin escalado con IA: sin entrada, o con la carpeta de videos, prepara las tomas desde los originales; error claro si la entrada no es un video ni una carpeta.
- Las capas finales no quedan sobre negro: el fondo se extiende con la última toma congelada (con el acercamiento, si lo hay).
- `afinar_toma.py` sale siempre con código 0 si imprimió el resultado.
- `procesar_tomas.py` imprime progreso por toma y el tiempo estimado (~20 s por toma con estabilización).
- `dimensiones` ignora carátulas incrustadas; `generar_hyperframes.py` avisa si el fondo es más corto que el reel y lista los pendientes de entrega.
- SKILL.md: caminos con y sin IA explícitos, advertencia de no canalizar `npx hyperframes render` en Git Bash, avisos sobre gráficos que tapan caras, tomas casi iguales y reel mudo sin música.
