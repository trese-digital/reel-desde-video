# Legibilidad de texto sobre video

Esta guía se limita a que **el texto se lea** sobre video en vertical. Para ideas de motion graphics, insumos de marca, reglas de Hyperframes y revisión por capa, ver `references/motion-graphics.md`.

`generar_hyperframes.py` entrega un esqueleto sin diseño: una sub-composición por capa con el texto plano y sus tiempos. El estilo lo pones tú (o el usuario con una plantilla propia).

## Zona segura (lienzo 1080×1920)

**Una sola regla**, la misma que mide `npx hyperframes check` (TikTok, Reels y Shorts a la vez). Todo texto importante va:

- **Vertical:** entre **y = 288 y y = 1248**.
- **Izquierda:** a **x ≥ 120**.
- **Derecha:** a **x ≤ 780** si el bloque toca la franja y = 840-1260 (ahí está el riel de botones de TikTok); a **x ≤ 888** si queda por completo arriba de y = 840.

Consecuencia: los márgenes simétricos de 136 px **no bastan**. En la mitad inferior de la zona el contenido va en la columna **x 120-780** (alineado a la izquierda o desplazado); un bloque centrado de 808 px de ancho se marca.

**Avisos `outside_safe_zone`** (son avisos, no errores): lo normal es corregirlos moviendo o achicando el bloque. Solo se aceptan si es un elemento decorativo sin texto o un titular grande (≥ 80 px) centrado que se pasa menos de 48 px del límite; en ese caso se marca el elemento con `data-layout-allow-safe-zone` y se anota en la entrega. `posicion: "abajo"` queda fuera de la zona por diseño: solo si el cliente lo pide, con ese mismo atributo y avisándole del riesgo (revisa la vista previa de la app antes de publicar).

Límites exactos del check en 1080×1920, para referencia: TikTok x 120-960 (y 240-840) y x 120-780 (y 840-1260); Instagram Reels x 65-1015, y 269-1248; YouTube Shorts x 48-888, y 288-1248. La regla de arriba es la intersección de los tres.

`posicion` de cada capa solo coloca el contenedor inicial (la columna x 120-780 en `zona_segura` y `centro`); tu diseño manda, pero debe respetar la regla.

## Longitud

- **Máximo ~5 palabras por línea** y 2 líneas por segmento (3 como tope). Si no cabe, corta la frase; no reduzcas la letra.
- Frases de acción y beneficio ("Todo en un solo lugar"), no párrafos. Los números de bloque (01, 02...) ayudan al ritmo.
- Texto en español de México; sin signos de más ni mayúsculas gritando.

## Contraste y tamaño

- El video cambia de claro a oscuro: **pon siempre un fondo detrás del texto** (degradado oscuro, franja, placa o sombra) en lugar de confiar en el color de la letra.
- Contraste mínimo AA (4.5:1 en texto normal, 3:1 en texto grande ≥ 56 px). `npx hyperframes check` lo mide.
- Tamaño en vertical: títulos de 80-110 px, rótulos de 60-90 px, texto auxiliar no menor a 30 px. Una o dos familias en total: una para títulos y otra de apoyo.
- Cifras con `font-variant-numeric: tabular-nums` si hay varias.

## Tiempos de lectura

- Un segmento necesita **al menos ~1.2 s completo en pantalla**, ya con la entrada terminada (regla práctica: 0.3 s por palabra + 0.6 s).
- Entrada de 0.3-0.6 s; salida de ~0.25 s **antes** del corte para que no se solape con la siguiente toma.
- El gancho dura lo que dura la toma 0 (1.5-2 s): menos de ~6 palabras en total.
- Una capa de cierre que se extiende después de la última toma da tiempo (3-4 s) para leer el CTA y el contacto.

## Que el texto no tape caras

Un rótulo (y su fondo oscuro) no debe caer sobre la cara ni sobre el sujeto de la toma: en una prueba real el panel del remate tapó la sonrisa del barista, que era lo que la toma quería mostrar. Mira el snapshot de **cada capa** antes de renderizar; si el texto tapa una cara, cambia el rótulo de posición (arriba o abajo del sujeto) o cambia la toma.

## Cierre sin logo y datos del cliente

- Sin logo, usa `contenido.nombre` como texto grande en la tipografía de marca; no dibujes ni inventes un logo.
- El contacto, los precios y las fechas son datos del cliente: **nunca los inventes**. Sin número, deja "Escríbenos por WhatsApp" y dilo al entregar.
- El fondo del cierre sigue con la última toma congelada: oscurécelo con un velo o ponle un color de marca para que el texto se lea, y centra el contenido en vertical para que la tarjeta no quede medio vacía.
