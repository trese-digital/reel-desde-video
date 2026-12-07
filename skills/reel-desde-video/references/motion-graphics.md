# Motion graphics con la identidad de cada marca

`generar_hyperframes.py` entrega una sub-composición vacía por capa (`compositions/<id>.html`) con sus tiempos. Aquí se diseña lo que va dentro. Esta guía es un **catálogo de ideas y reglas**, no plantillas: cada marca debería verse distinta.

## 1. Insumos de marca (antes de diseñar)

De dónde salen y qué hacer si faltan:

| Insumo | Fuente | Si falta |
|---|---|---|
| Colores y tipografías | Kit o manual de marca del cliente (o el campo `marca` de `tomas.json`) | **Pregunta**; no los inventes. Como último recurso, toma el color dominante del logo y una sola familia sobria |
| Logo | Archivo del cliente; `python scripts/separar_logo.py logo.jpg assets` lo vuelve PNG transparente y, si hay hueco, lo parte en icono y texto | Sin logo, usa el nombre del negocio como texto (`contenido.nombre`); **no dibujes ni inventes un logo** |
| Datos (precios, fechas, dirección, contacto) | El cliente | Déjalos genéricos y anótalo en la entrega; nunca los inventes |
| Plantillas propias del usuario | Una carpeta o composiciones que ya use | **Pregunta dónde están y úsalas**: copia su HTML dentro de la capa y llénalo con `contenido` |

Si el usuario tiene un kit (por ejemplo una carpeta de marca con colores, fuentes y reglas de uso del logo), léelo antes de diseñar y respeta sus reglas.

## 2. Antes de construir algo a mano

1. Busca en el catálogo de bloques de Hyperframes: `npx hyperframes catalog <palabra>` (por ejemplo `catalog transition`, `catalog text`, `catalog --tag social`) o la skill `/hyperframes-registry`. Se instala con `npx hyperframes add <nombre>` y queda como código editable.
2. Si están instaladas, usa las skills `hyperframes` (contrato y flujo de trabajo) y `hyperframes-animation` (patrones de animación GSAP). Si no lo están, `npx hyperframes docs gsap` y `npx hyperframes docs data-attributes` dan la referencia local.
3. Solo si nada sirve, constrúyelo con HTML + CSS + GSAP.

## 3. Catálogo de ideas

Mezcla pocas ideas por reel: la coherencia importa más que la cantidad.

- **Tipografía cinética:** las palabras entran una por una desde una máscara (`overflow: hidden` + `yPercent`), por escalonado; una palabra clave cambia de color o tamaño; subrayados que se dibujan (`scaleX` de 0 a 1); letras que se acomodan en el golpe del beat.
- **Máquina de escribir, palabra por corte, carrusel y mosaico:** el texto aparece letra por letra (opacidad escalonada por carácter, no animes el ancho); una palabra grande por cada corte; recortes que se deslizan en fila (`x`); una rejilla de celdas que se arma con escalonado (`scale` y `opacity`). Son los patrones que más piden las referencias (ver `references/referencias.md`).
- **Revelado de logo por partes:** el icono entra con escala y rebote suave y el nombre se revela de izquierda a derecha detrás de una máscara; un barrido de luz cruza el logo una vez.
- **Cintillos y banners:** una franja de color que entra por un lado con el texto corriendo dentro; sirve para el nombre del lugar o una promoción.
- **Etiquetas de precio:** un círculo o placa que "rebota" en el corte con el precio grande y un detalle pequeño; los números pueden contar de 0 al valor.
- **Contadores y cuentas regresivas:** números grandes que cuentan (días para un evento, porcentaje de descuento); tabulares (`font-variant-numeric: tabular-nums`) para que no bailen.
- **Mapas y pines de ubicación:** un pin que cae y rebota sobre un mapa simple dibujado en SVG, con el nombre de la colonia o la dirección.
- **Flechas y resaltados que siguen un objeto:** un círculo o corchete dibujado que apunta a un detalle del producto; si el objeto se mueve, anímalo a mano con puntos clave de la toma (revisa con snapshots).
- **Transiciones de diseño:** barridos de color, formas que crecen y cubren la pantalla, máscaras con la forma del logo; van en el corte y, si hay música, en el beat.
- **Stickers e insertos de foto:** una foto o ícono que entra con ligera rotación y sombra, para una oferta o un dato.
- **CTA final animado:** botón o placa que entra con rebote y un brillo que lo cruza una vez; después, el contacto. Es la capa `cierre`.

## 4. Reglas del contrato de Hyperframes que más se rompen

- Cada animación es un **`fromTo`** (estado inicial y final explícitos) dentro del timeline de la capa; los `from`/`to` sueltos se rompen al buscar en el video.
- **No animes el elemento `.clip`** (el contenedor con `data-start`): el framework controla su visibilidad. Anima los hijos.
- **No uses CSS `transform` ni `transition` en lo que anima GSAP** (se pelean). Posiciona con `left/top` y deja el movimiento a GSAP.
- **Anima solo `transform` y `opacity`** (`x`, `y`, `scale`, `rotation`, `opacity`, `xPercent`/`yPercent`, `scaleX`). Hyperframes marca como **error** animar `letterSpacing` y cualquier propiedad de layout (`width`, `height`, `top`, `left`, `fontSize`, `margin`…): se ajusta a pixel entero y **vibra en el render**. El tracking va fijo en el CSS; para "abrir" un texto, anima `opacity` y `y`, o `scaleX` de una línea.
- Nada no determinista: sin `Math.random()`, `Date.now()` ni peticiones de red en la animación.
- **Fuentes:** solo las empaquetadas en Hyperframes se cargan solas (por ejemplo Inter, Montserrat, Poppins, Oswald, Playfair Display); para una fuente propia declara `@font-face` apuntando a un archivo en `assets/`.
- **`id` únicos** en todo el proyecto: el esqueleto usa `<id-de-capa>-contenido`; si agregas elementos, mantén el prefijo.
- Registra el timeline de cada sub-composición en `window.__timelines["<id>"]` (ya viene en el esqueleto).
- Un texto en una capa que se traslapa con otra necesita `data-layout-allow-overlap`.

## 4b. Estándar mínimo y patrones resueltos

**Diseñar cada capa es obligatorio** (ver la lista de verificación en `SKILL.md`): el esqueleto con texto blanco y sombra no se entrega. Los patrones siguientes salen de un caso real (un reel de cafetería de 5 capas) y se describen como **técnicas, no como plantilla**: cambia fuentes, colores y formas según la marca.

- **Titular serif con palabra clave en cursiva de color acento.** Un titular display/serif grande (90-112 px, negrita) donde la palabra que carga el mensaje va en cursiva (`<em>`), en peso un poco menor y en un tono más claro del acento. Encima, un **kicker en sans** en mayúsculas, 28 px, **tracking amplio fijo en CSS** (~0.3 em) y color acento. Dos niveles de jerarquía, dos familias.
- **Velo en degradado detrás del texto.** Un bloque a todo el ancho con `linear-gradient` vertical que parte de transparente, sube a ~60-85 % de opacidad de un tono oscuro de la paleta y puede volver a transparente. Se desvanece al entrar y sale un instante antes que el texto. Resuelve la legibilidad sin tapar toda la toma (`data-layout-ignore` en el velo).
- **Máscara por palabra.** Cada línea es un contenedor `overflow: hidden` (con un poco de `padding-bottom` para no cortar descendentes) y cada palabra dentro sube con `yPercent` de ~118 a 0, con escalonado de ~0.07 s y `power3.out`. Una **línea de acento** que se dibuja con `scaleX` (de 0 a 1, desde el centro o el borde) acompaña. Salida limpia: todo el bloque baja su opacidad y sube unos 14 px ~0.25 s antes del corte.
- **Número de bloque con barra.** Un número pequeño en sans con tracking y una barra fina que se dibuja a su lado (`scaleX`), encima del titular, para dar ritmo entre bloques.
- **Etiqueta de precio con contador y sello.** Una tarjeta clara con sombra suave: banda superior oscura con el nombre de la promoción en mayúsculas con tracking; precio enorme en serif con el signo en superíndice de color acento; el número **cuenta de 0 al valor** (un objeto proxy animado con GSAP cuyo `onUpdate` escribe el texto redondeado); una línea que se dibuja; un detalle en cursiva; y un **sello circular** de color acento, ligeramente rotado, que entra con rebote (`back.out`, escala y rotación). Entra en el corte de la toma.
- **Logotipo tipográfico cuando no hay logo.** Un ícono simple dibujado en SVG que tenga que ver con el giro (por ejemplo una taza con vapor, cuyo trazo se dibuja con `strokeDasharray`/`strokeDashoffset`), el nombre en serif cursiva grande y una segunda palabra en sans con tracking muy amplio (con un `padding-left` igual al tracking para que quede centrada). Es una composición de texto, no un logo inventado: dilo en la entrega.
- **Cierre con fondo propio y CTA con brillo.** Como el último cuadro queda congelado, el cierre trae su propio fondo (un degradado radial claro que aparece en ~0.5 s). Debajo del logotipo: un separador que se dibuja, un botón en píldora con rebote y una **franja de brillo diagonal** que lo cruza una sola vez (animación de `x`), y el contacto en texto pequeño. El CTA y el contacto son variables de composición.
- **Paleta de 3 colores tomada del material:** una tinta oscura, un acento (cobre, ocre) y un tono crema, sacados de los tonos de las tomas y la marca; con ellos se hacen los velos, la tipografía y el cierre.

## 5. Zona segura, caras y ritmo

- Zona segura (la misma que mide `hyperframes check`): texto entre **y = 288 y 1248**, a **x ≥ 120** y con borde derecho a **x ≤ 780** si toca la franja y = 840-1260 (riel de TikTok) o a **x ≤ 888** si queda arriba de y = 840. Los márgenes simétricos de 136 px no bastan; regla completa y cuándo se acepta un aviso en `references/diseno-textos.md`.
- **No tapes caras ni el sujeto de la toma.** Mira el snapshot: si el gráfico cae sobre una cara, muévelo (arriba/abajo del sujeto) o cambia la toma.
- **Ritmo:** el gráfico aparece **en el corte o en el beat** (a 120 BPM un beat dura 0.5 s), tarda 0.3-0.6 s en entrar, se queda al menos ~1.2 s leíble y sale ~0.25 s antes del siguiente corte. Un gráfico por toma es suficiente; si todo se mueve a la vez nada se lee.
- Con fondo claro u oscuro cambiante, pon siempre un **fondo propio** al texto (velo, franja, placa).
- Legibilidad de texto (tamaños, contraste, longitud): `references/diseno-textos.md`.

## 6. Revisión de cada capa antes de renderizar

1. `npx hyperframes check --json` sin errores. Los avisos `outside_safe_zone` se corrigen moviendo el bloque o se aceptan solo bajo la regla de `references/diseno-textos.md`; los de contraste se revisan a ojo.
2. `npx hyperframes snapshot --at <segundos>` en **cada capa**: al principio (entrada), a la mitad (estado final) y cerca del final (salida). **Mira las imágenes.**
3. Confirma: nada fuera de la zona segura, ninguna cara tapada, contraste legible, el gráfico aparece en el corte.
4. Render a archivo, sin canalizar: `npx hyperframes render -q delivery -o renders/raw.mp4 > render.log 2>&1`.
