---
name: reel-desde-video
description: 'Convierte videos grabados con celular (incluso los comprimidos por WhatsApp) en un reel vertical 9:16 profesional para Instagram, TikTok o Shorts: elige las mejores tomas midiendo cada cuadro, aplica el look configurado (color, estabilización, acercamiento, cámara lenta, transiciones) y arma capas de texto, motion graphics, logo y cierre diseñadas con la identidad de la marca. También replica un reel de referencia (link o video): lo descompone en ritmo, look y capas y lo rehace con el material del usuario. Úsala SIEMPRE que alguien pase videos grabados (evento, negocio, producto, obra, local) y pida "hazme un reel/promocional con esto", "edita estos videos", "ponle motion graphics", "que se vea profesional/cinematográfico", "hazlo como este reel", "copia el estilo de este link", "replica este video". NO es para video 100 % IA desde cero, tutoriales de pantalla ni explicadores animados sin video grabado.'
license: MIT
compatibility: Requiere ffmpeg/ffprobe (con libx264, vidstab y loudnorm), Python 3.10+ con numpy, pillow y opencv-python, y Node 18+ para npx hyperframes. Opcional - cuenta y MCP de Higgsfield para escalado con IA y musica; curl para subir archivos.
---

# Reel desde video grabado

Convierte material crudo de celular en un reel que se vea hecho por un editor: tomas elegidas con datos, el look que pida la marca, motion graphics y textos que la plataforma no tapa, y un cierre con el logo real del negocio.

La idea central: **el material manda**. Un reel bonito con tomas movidas se ve amateur; uno sencillo con tomas nítidas se ve profesional. Por eso primero se mide, luego se elige, y al final se decora. Y **nada viene predeterminado**: el look (`estilo`) y las capas (`capas`) se configuran en `tomas.json`; sin ellos, el fondo sale neutro.

**Alcance: solo video grabado.** Toda imagen del reel sale del material que grabó el usuario o su cliente; encima van textos, logo y motion graphics. La IA opcional (escalado, música) **mejora** lo grabado, nunca genera escenas o tomas nuevas. Si piden video generado desde cero, un explicador animado sin grabación o un tutorial de pantalla, esta skill no aplica.

## Requisitos

- `ffmpeg` (con `libx264`, `vidstab`, `loudnorm`), Python 3.10+ con `numpy`, `pillow`, `opencv-python`.
- Node 18+ y Hyperframes (`npx hyperframes`) para las capas.
- Opcional: cuenta de Higgsfield (MCP) para escalar con IA (Topaz) y generar música. Sin ella el flujo funciona igual; solo se pierde nitidez extra y la música debe ponerla el usuario.

## Flujo

Trabaja en una carpeta de proyecto con `videos/` (originales, sin tocar), `analisis/`, `assets/` y `salida/`. Toda decisión queda en `tomas.json` (formato en `references/tomas-json.md`: `tomas`, `estilo`, `capas`); los scripts leen de ahí, así un cambio del cliente ("cambia la toma 5") se rehace en minutos.

0. **Referencia (si el usuario pasa un link o un video de ejemplo).** Opcional; salta al paso 1 si no hay. Corre `python scripts/desmenuzar_referencia.py <url|archivo.mp4> referencia/` (con URL usa `yt-dlp` y quita los parámetros de rastreo): escribe `receta.json` (cortes, ritmo, BPM, color, movimiento de cámara, pistas de texto) y hojas de revisión. **Mira las hojas** (`hoja_tomas.jpg` y `hoja_densa_N.jpg`, un cuadro cada ~0.33 s para ver cómo se animan los textos) y escribe la receta **en palabras**: ritmo, look, tipografía y animación de las capas, estructura (gancho, desarrollo, cierre). Dile al usuario **qué se puede replicar con su material y qué no** (cámara lenta real necesita 60 fps o más, el macro necesita tomas cercanas, los recortes de platillos necesitan quitar el fondo) y usa la receta en los pasos de look (5) y capas (6 y 10). Se replica el **formato y la técnica**, nunca su música, logo, textos literales ni material; la referencia no se redistribuye. Guía completa en `references/referencias.md`.
1. **Inventario.** `ffprobe` de cada video: duración, resolución, orientación. Quita duplicados exactos (mismo hash). Anota cuáles son horizontales: al recortarlas a 9:16 pierden ~45 % de resolución, así que solo sirven para planos cerrados o quietos.
2. **Entender el contenido.** Hoja de contacto por video (16 cuadros con marca de tiempo) y míralas. Identifica el negocio, el logo/uniformes, lo que se ofrece y lo que conviene NO mostrar (marcas de terceros, alcohol, caras de personas sin permiso).
3. **Medir cada cuadro.** `python scripts/analizar_cuadros.py videos analisis` → `cuadros.csv` y ranking `ventanas.csv` de ventanas de 1.5 s (nitidez, sacudida, movimiento, exposición; castiga horizontales y avisa de baja resolución).
4. **Revisar a ojo el top.** `python scripts/hojas_revision.py videos analisis --top 33` y mira las hojas. El ranking favorece texturas aunque no vendan nada: el puntaje filtra lo malo, tu ojo elige lo que cuenta la historia. Para afinar una toma buena pero inestable: `python scripts/afinar_toma.py videos/x.mp4 60 90 --dur 2`.
   **Revisión obligatoria de cada toma elegida** (hojas de `hojas_revision.py --tomas tomas.json`, cuadro por cuadro): busca (a) logos y marcas de otros negocios, en pantallas, etiquetas, latas, botellas o uniformes; (b) menús, pizarrones y precios de otros lugares; (c) caras de personas que no son del negocio. Lo que aparezca se **descarta**, se **recorta con `cx`** (solo horizontales) o se **anota en la entrega**; nunca lo dejes pasar en silencio. Cuidado con el último cuadro de cada toma que cierre el reel: se congela si una capa se extiende después.
5. **Proponer el look.** Antes de procesar, **propón al usuario 2 o 3 looks** con opciones según el material y el cliente (por ejemplo: "cine cálido", "natural y limpio", "sin corrección de color"), con lo que implica cada uno, y anota el elegido en `estilo` (color, estabilizar, acercamiento, viñeta, transiciones, grano). Guía y cadenas de ffmpeg en `references/estilos.md`. Sin `estilo`, todo es neutro: no apliques un look por tu cuenta; si el usuario no opina, propón `natural` y dilo al entregar. Por toma puedes cambiar `velocidad` (cámara lenta), `zoom`, `color` y `estabilizar`.
6. **Armar la historia en `tomas.json`.** Elige las tomas (1.5-2 s cada una) y las `capas` que las acompañan (ver "Estructuras posibles"). No uses dos ventanas casi iguales del mismo clip (si `analizar_cuadros.py` da ventanas vecinas, elige solo una). Marca `"estabilizar": false` en tomas con movimiento de cámara intencional. **Si hay música, corta al beat:** `python scripts/beat.py musica.mp3` da el BPM, la confianza, la fase (el primer beat, en segundos) y los tiempos de beat; con `--cortes N --cada K` sugiere N tomas de K beats con los cortes sobre la rejilla y las `dur` ya en cuadros exactos (pégalas en `tomas.json`). Las duraciones que no son un número entero de cuadros (0.25 s a 30 fps = 7.5) no descuadran: los scripts redondean los **inicios acumulados** y reparten 8/7 cuadros, y `duracion.py` reporta el total en cuadros y avisa de tomas de menos de 3 cuadros. **Duración:** el reel dura lo que suman las tomas, más lo que una capa se extienda después de la última (un cierre `fin-0.5` → `fin+3.5` suma 3.5 s); para llegar a la duración pedida ajusta tomas o capas y compruébalo con `python scripts/duracion.py tomas.json --objetivo 20`.
7. **Camino sin IA o con IA** (el escalado es lo único opcional; lo demás es obligatorio):
   - **Sin IA:** no hagas nada aquí. `procesar_tomas.py` (paso 8) prepara solo las tomas desde los originales.
   - **Con IA:** `python scripts/preparar_tomas.py tomas.json salida/nativo.mp4` une las tomas a resolución nativa; súbelo a Higgsfield y escálalo con Topaz 1080p 9:16 (ver `references/higgsfield.md`). Si luego cambian 1-2 tomas, escala solo esas con `--solo` y empálmalas con `empalmar.py`: no repitas todo.
8. **Procesar.** Aplica el `estilo` (solo lo que pida) y extiende el fondo con la última toma congelada para que las capas finales no queden sobre negro. Sin textos.
   - **Sin IA:** `python scripts/procesar_tomas.py tomas.json assets/fondo.mp4` (o pasando la carpeta de videos como entrada).
   - **Con IA:** `python scripts/procesar_tomas.py tomas.json salida/escalado.mp4 assets/fondo.mp4` (la entrada es el .mp4 escalado, que contiene solo las tomas, no la carpeta).
   - Con estabilización o acercamiento tarda ~20 s por toma en CPU (8 tomas ≈ 2.5 min): imprime una línea por toma; si tu entorno corta a los 2 min, córrelo en segundo plano.
9. **Logo.** `python scripts/separar_logo.py logo.jpg assets` → PNG transparente; si hay icono + texto separados, los parte para animarlos por separado. **Sin logo:** omite este paso y pon el nombre del negocio en `contenido.nombre` de la capa de cierre; no inventes un logo.
10. **Capas: esqueleto y diseño (el diseño es obligatorio).** `python scripts/generar_hyperframes.py tomas.json proyecto-hf` crea el proyecto Hyperframes con el fondo, la música y **una sub-composición por capa** (`compositions/<id>.html`) con sus tiempos ya calculados y el contenido como texto plano. **Ese esqueleto nunca se entrega: cada capa se diseña** en su comentario `DISEÑA AQUÍ`, con la identidad de la marca (colores, fuentes, logo, plantillas propias del usuario o la receta de la referencia). Sigue `references/motion-graphics.md` (insumos, catálogo, patrones resueltos, reglas del contrato) y `references/diseno-textos.md` (legibilidad). **Sin diseño no se renderiza la entrega.** Estándar mínimo, para cada capa:
    - [ ] jerarquía tipográfica de **2 niveles**: kicker en sans espaciado y titular en display/serif grande;
    - [ ] **máximo 2 familias** de fuente;
    - [ ] **paleta de 2-3 colores** tomada de la marca o del material;
    - [ ] **velo o fondo** para legibilidad sobre el video;
    - [ ] animación de **entrada por palabra o línea con máscara** y **salida limpia** antes del corte;
    - [ ] **zona segura** (la que mide `hyperframes check`: y 288-1248, x ≥ 120, borde derecho ≤ 780 si toca y 840-1260 o ≤ 888 si queda arriba) y ninguna cara tapada;
    - [ ] **nada genérico** tipo "texto blanco con sombra";
    - [ ] solo se animan `transform` y `opacity` (nunca `letterSpacing` ni propiedades de layout).

    Luego, dentro: `npx hyperframes check --json` (cero errores) y `npx hyperframes snapshot --at ...` en **cada capa**. **Mira los snapshots antes de renderizar**, repasa la lista y confirma que nada tape una cara: si la tapa, cambia la capa de posición o cambia la toma. Render: `npx hyperframes render -q delivery -o renders/raw.mp4 > render.log 2>&1` (**no canalices el render con `| tail`/`| head` en Git Bash**: corta el proceso y no genera el archivo; redirige a un archivo).
11. **Exportar.** `python scripts/exportar.py renders/raw.mp4 salida/reel.mp4 --mb 100 --tomas tomas.json` → grano según `estilo.grano` (0 por defecto), audio a -14 LUFS, bitrate limitado a 16 Mbps (`--mbps-max`) para que un reel corto no se infle hasta el tamaño máximo, aviso si el origen es de baja resolución y copia ligera para celular. Sin música el reel sale **mudo**: dilo en la entrega.

**Entrega.** El MP4 de alta calidad, la copia ligera y un mensaje con: qué tomas usaste, qué look elegiste, el costo en créditos si usaste Higgsfield, y una **lista de pendientes** que incluya siempre: contacto (número de WhatsApp o teléfono), música (si el reel sale mudo), logo (si se usó solo el nombre), marcas de terceros que quedaron visibles (cuáles y en qué toma) y resolución de origen baja (y que lo ideal son los originales del celular).

## Estructuras posibles (ideas, no reglas)

Las capas son libres; combina o inventa según el caso:

- **Gancho → bloques → remate → cierre:** una pregunta sobre la toma más atractiva, 4-6 bloques de 1-3 tomas con un rótulo cada uno, un remate sobre una toma amplia y el cierre de marca.
- **Antes y después:** dos tomas del mismo plano con un barrido de motion graphics entre ellas y una etiqueta en cada una.
- **Lista de productos con precios:** una etiqueta animada de precio por toma, con nombre y detalle; precios siempre del cliente.
- **Recorrido de un lugar:** tomas en movimiento (`estabilizar: false`), pines o rótulos con el nombre de cada área y la dirección al final.
- **Testimonio con rótulos:** una cita corta en pantalla, el nombre de quien habla y el logo al cierre.
- **Cuenta regresiva de evento:** un contador grande (días, horas) sobre tomas del lugar y el CTA con la fecha.

## Decisiones que se le preguntan al usuario (antes, no después)

Una sola vez y juntas, con opciones: el look (las 2-3 propuestas del paso 5), el texto del gancho y del cierre si no es obvio, el contacto (WhatsApp/teléfono) — nunca lo inventes, deja "Escríbenos por WhatsApp" sin número —, los insumos de marca que falten (colores, fuentes, logo; si el usuario tiene plantillas propias, dónde están) y dónde van los textos (zona segura o abajo; ver Gotchas). Lo demás decídelo tú y explícalo al entregar.

## Gotchas

- **Elegir tomas a ojo sobre hojas de contacto mete tomas malas.** En el piloto, 4 de 15 tomas elegidas viendo miniaturas estaban movidas o barridas. Mide primero (`analizar_cuadros.py`) y revisa a ojo solo el top.
- **Las miniaturas mienten sobre la nitidez.** Un cuadro a 200 px se ve bien aunque el video esté barrido. Las hojas de revisión usan media resolución nativa por eso; no las reduzcas más.
- **vidstab arruina los travellings.** Si la cámara avanza a propósito (paneo sobre una mesa, recorrido), el estabilizador lo trata como sacudida y mete un zoom enorme que deja la toma oscura y borrosa. Marca esas tomas con `"estabilizar": false`.
- **Los clips horizontales recortados a 9:16 quedan en ~324 px de ancho** si vienen de WhatsApp. Úsalos solo para planos cerrados (un logo bordado, un detalle) y castígalos en el ranking.
- **El escalado con IA mejora, no hace milagros.** Topaz limpia bloques de compresión y bordes, pero un video de WhatsApp sigue viéndose suave. Pide los originales del celular (por Drive o como documento) cuando la calidad importe.
- **Las plataformas tapan abajo y a la derecha.** En 1080×1920, Instagram/TikTok/Shorts ponen nombre, pie de foto y botones debajo de ~1250 px y un riel de botones a la derecha (en TikTok empieza en x = 780 entre y = 840 y 1260). Regla única (la que mide `hyperframes check`): texto entre y 288 y 1248, x ≥ 120, borde derecho ≤ 780 si toca y 840-1260 o ≤ 888 si queda arriba; los márgenes de 136 px simétricos **no bastan**. `"posicion": "zona_segura"` coloca el contenedor en la columna x 120-780. Un aviso `outside_safe_zone` se corrige moviendo el bloque; solo se acepta (marcándolo con `data-layout-allow-safe-zone` y anotándolo en la entrega) si es decorativo o un titular grande centrado que se pasa menos de 48 px (detalle en `references/diseno-textos.md`). `"abajo"` queda fuera de la zona por diseño: solo si el cliente lo pide, avisándole del riesgo.
- **El ranking premia la textura, no la historia.** Hielo con latas, pilas de platos y cuadros de mantel puntúan alto. Úsalo como filtro de calidad, no como guion.
- **Marcas de terceros y alcohol.** Latas de cerveza, refrescos o logos ajenos salen nítidos y puntúan alto; déjalos fuera salvo que el cliente lo pida (publicidad de alcohol tiene reglas propias en Meta y TikTok).
- **Las marcas ajenas se cuelan aunque las busques de memoria.** En una prueba con material de cafetería quedaron en el reel el logo de otro negocio en una pantalla (~4 s, incluido el remate), un pizarrón con el menú y los precios de otro lugar bajo el rótulo "Ven y conoce el menú", jarabes con etiqueta y latas de marca. Revisa cada toma elegida en las hojas (paso 4) y descarta, recorta con `cx` o anota en la entrega.
- **El camino sin IA no necesita `preparar_tomas.py`.** `procesar_tomas.py` prepara las tomas desde los originales si omites la entrada o le pasas la carpeta de videos. Con IA, la entrada es el .mp4 escalado (solo las tomas, en orden), no la carpeta.
- **Las capas finales no pueden quedar sobre negro.** El fondo debe durar lo que dura el reel; `procesar_tomas.py` lo extiende con la última toma congelada. Si usas un `fondo.mp4` viejo (solo las tomas), `generar_hyperframes.py` avisa. Y recuerda que el último cuadro de la última toma se ve varios segundos: que no muestre un menú ajeno ni una cara a medio gesto.
- **No canalices `npx hyperframes render` con `| tail`/`| head` en Git Bash:** el proceso se corta (termina a los segundos, exit 0, sin archivo). Redirige a un archivo: `... > render.log 2>&1`.
- **Hyperframes marca como error animar `letterSpacing` (y cualquier propiedad de layout).** Se ajusta a pixel entero y vibra en el render. Anima solo `transform` u `opacity` (`x`, `y`, `scale`, `rotation`, `opacity`, `yPercent`, `scaleX`); el tracking va fijo en el CSS.
- **Una capa sin diseñar no es una entrega.** El esqueleto es texto blanco con sombra; pasa el estándar mínimo del paso 10 antes de renderizar.
- **Una referencia no se copia.** De un reel ajeno se toma el formato (ritmo, estructura, tipo de animación), no su música, logo, textos literales ni material; y no se publica ni se guarda en la entrega.
- **Un gráfico puede tapar la cara del sujeto.** En la prueba, el panel del remate cayó sobre la sonrisa del barista. Mira el snapshot de cada capa antes de renderizar.
- **Sin `estilo` el resultado es plano a propósito.** Si el reel se ve "crudo", no es un error: falta elegir un look (paso 5). No lo apliques sin que el usuario lo sepa.
- **`zoompan` de ffmpeg vibra en movimientos lentos** (redondea a pixel entero). Los acercamientos se hacen con interpolación subpixel en Python (ya en `procesar_tomas.py`).
- **Cámara lenta sin `interpolar` repite cuadros.** Con `velocidad` 0.5 se ve algo entrecortado; `"interpolar": true` lo suaviza (más lento, puede dejar artefactos con movimiento rápido).
- **No inventes el contacto, los precios ni datos del negocio.** Si falta el número, déjalo genérico y dilo en la entrega.
- **Higgsfield: la subida directa con Python da 403**; usa `curl` con los encabezados `Content-Type` e `If-None-Match: *` (`scripts/subir_higgsfield.py` lo hace). Si `media_confirm` falla una vez, reintenta.
- **Un archivo abierto en el reproductor no se puede sobrescribir en Windows.** Exporta cada versión con nombre nuevo (`-v2`, `-v3`).

## Cuándo leer referencias

- El usuario pasa un link o video de referencia ("hazlo como este reel") → `references/referencias.md`
- Vas a escribir o editar `tomas.json` → `references/tomas-json.md` (y `ejemplos/tomas.ejemplo.json`)
- Vas a proponer o ajustar el look, la cámara lenta o las transiciones → `references/estilos.md`
- Vas a diseñar capas, motion graphics o el cierre → `references/motion-graphics.md`
- Dudas de legibilidad de texto (zona segura, tamaños, tiempos) → `references/diseno-textos.md`
- Vas a escalar con IA o generar música → `references/higgsfield.md`
- Dudas de qué toma usar o cómo leer las métricas → `references/criterios-tomas.md`
