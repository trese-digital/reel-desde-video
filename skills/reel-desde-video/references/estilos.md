# Estilos: el look se configura, no viene fijo

Sin `estilo` en `tomas.json` el fondo sale **neutro**: las tomas unidas, sin color, estabilización, acercamiento, viñeta ni transiciones. Cada efecto se enciende en `estilo` (global) y se puede sobreescribir por toma. Esta guía dice qué hace cada opción, cuándo conviene y qué ffmpeg corre por debajo.

## Cómo proponer un look

Antes de procesar, **propón al usuario 2 o 3 looks** según el material y el cliente (y anota el elegido en `estilo`). Pregunta qué quiere transmitir (cálido, limpio, dramático, deportivo) y mira el material: ¿hay poca luz?, ¿se ve de celular?, ¿hay cámara en mano?, ¿el cliente ya tiene una paleta?

| Si el material/cliente es… | Propón | Por qué |
|---|---|---|
| Comida, bebidas, espacios cálidos; quiere "premium" | `color: "cine"`, viñeta 0.2-0.32, acercamiento 0.04, alternar | Contraste y calidez de película; el acercamiento da vida a tomas quietas |
| Tienda, servicios, inmuebles; quiere "limpio y real" | `color: "natural"`, viñeta 0-0.15, acercamiento 0.02-0.03 | Corrige sin cambiar los colores del producto |
| Producto con colores de marca críticos | `color: "ninguno"` o `"natural"`, sin viñeta | No altera el color de la marca |
| El cliente (o el fotógrafo) entregó un LUT | `color: "lut:assets/marca.cube"` | Usa exactamente su look |
| Cámara en mano con sacudida | `estabilizar: true` | vidstab; apágalo en travellings |
| Reel con música rítmica | transiciones `auto` o lista con destellos en el beat | Los cortes marcan el ritmo |
| Material de baja resolución | acercamiento ≤ 0.03, grano 2-3 | Menos ampliación; el grano disimula bloques |

Si el usuario no opina, empieza por `natural` y explica al entregar qué elegiste.

## `color`

| Valor | Qué hace | Cadena de ffmpeg |
|---|---|---|
| `"ninguno"` | Sin corrección | — |
| `"natural"` | Corrección suave: algo más de contraste y saturación y un poco de nitidez | `eq=saturation=1.05:contrast=1.03,cas=0.25` |
| `"cine"` | Look de película cálido: curva con negros levantados y altas luces suaves, balance de color (sombras algo azules, luces cálidas), saturación 1.07, **halación** suave (copia desenfocada que se suma en "screen" al 11 %) y nitidez | `curves=master='0/0.035 0.25/0.215 0.5/0.5 0.75/0.79 1/0.965',colorbalance=rs=-0.02:bs=0.05:rm=0.02:bm=-0.01:rh=0.05:gh=0.015:bh=-0.05,eq=saturation=1.07:contrast=1.03,split[a][b];[b]gblur=sigma=28[bl];[a][bl]blend=all_mode=screen:all_opacity=0.11,cas=0.3` |
| `"lut:ruta/archivo.cube"` | Aplica un LUT 3D (`.cube`) del cliente o propio; ruta relativa a `tomas.json` | `lut3d=file=<archivo>` |

Por toma, `color` sobreescribe el global (útil para una toma oscura o con otra luz).

## `estabilizar`

`vidstab` en 2 pasadas por toma: `vidstabdetect=shakiness=6:accuracy=12` y `vidstabtransform=smoothing=30:zoom=3:interpol=bicubic`. Conviene en cámara en mano; **apágalo** (`"estabilizar": false` en la toma) cuando la cámara se mueve a propósito (travelling, paneo): lo trata como sacudida y mete un zoom enorme. Añade un zoom del 3 % para tapar los bordes.

## `acercamiento`, `alternar` y `zoom`

Movimiento lento dentro de cada toma con interpolación subpixel (no `zoompan`, que vibra). `acercamiento: 0.04` acerca un 4 % a lo largo de cada toma; con `alternar: true` las tomas impares se **alejan** (de 1.04 a 1.0), lo que da ritmo. Por toma, `zoom` pone su propio valor (0 = sin movimiento; negativo = aleja). Con material de baja resolución, no pases de 0.03.

## `vineta`

Oscurece suavemente las esquinas: `1 - intensidad × (0.6·x² + 0.5·y²)`, nunca bajo 0.35. 0.15 casi no se nota; 0.32 es la viñeta clásica de cine; 0.5 es dramática.

## `velocidad` e `interpolar` (por toma)

`velocidad: 0.5` = cámara lenta: se leen `dur × 0.5` s del original y se estiran a `dur` con `setpts=PTS/0.5`. Sin `interpolar`, ffmpeg repite cuadros (se ve un poco entrecortado); con `"interpolar": true` usa `minterpolate=mi_mode=mci` para generar cuadros intermedios (más suave, pero lento y puede dejar artefactos en movimientos rápidos). Funciona mejor con 0.5 o más; para velocidades altas (`2`) no hace falta.

## `transiciones`

- `"corte"`: todo en corte directo (neutro).
- `"auto"`: fundido a negro breve (4 cuadros de cada lado, nunca llega a negro puro) al inicio de la 1.ª, 3.ª, 5.ª… capa de **texto** anclada a una toma (sin contar la toma 0) y de la última. Alternar fundido y corte da ritmo sin cansar.
- Lista `[{"antes_de_toma": i, "tipo": ..., "dur": s}]`, con `i` de 1 en adelante:

| Tipo | Qué hace | `dur` por defecto |
|---|---|---|
| `fundido_negro` | La imagen baja a ~25 % de luz en el corte y vuelve (la mitad de `dur` a cada lado) | 0.27 s |
| `fundido_cruzado` | Disolvente: durante los primeros `dur` s de la toma `i`, la toma anterior queda congelada en su último cuadro y se funde con la nueva. No cambia la duración del reel | 0.5 s |
| `destello_blanco` | Un destello blanco en el corte (hasta 85 %), bueno sobre un golpe de música | 0.2 s |
| `corte` | Sin efecto | — |

## `grano`

Lo lee `exportar.py` (con `--tomas tomas.json`): `noise=alls=<grano>:allf=t`. 0 = sin grano; 2-3 da un acabado fílmico y disimula bloques de compresión, pero consume bitrate. `--grano` en la línea de comandos tiene prioridad.
