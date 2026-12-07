# Replicar un reel de referencia

El usuario pasa un link o un video de ejemplo ("hazlo como este reel"). El flujo: **descomponer la referencia en una receta, mirarla, decidir qué se puede replicar con el material del usuario, y convertir la receta en `tomas.json`** (tomas + `estilo` + `capas`).

## Lo ético y lo legal (léelo primero)

- Se replica el **formato y la técnica** (ritmo, cortes, tipo de animación, estructura), **no el contenido**: nada de su música, su logo, sus textos literales ni su material. Las frases de tendencia genéricas ("this is your sign to…") sí se pueden usar.
- La referencia es solo para **analizar**: no se redistribuye, no se publica ni se copia al repositorio de la skill ni a la entrega. Los textos y el material de la entrega son del cliente.
- No cites ni nombres la cuenta de la referencia en capas, notas de `tomas.json` ni en lo que se publica.

## 1. Descomponer

```
python scripts/desmenuzar_referencia.py <url|archivo.mp4> referencia/
```

- Con URL usa `yt-dlp` (`pip install yt-dlp`) y **quita los parámetros de rastreo** (todo lo que va después de `?`) antes de descargar. Funciona sin sesión con reels públicos; si el video es privado o pide login, pide al usuario el archivo .mp4.
- Escribe `receta.json` y las hojas de revisión en la carpeta de salida:
  - `hoja_tomas.jpg`: un cuadro por toma, con su marca de tiempo.
  - `hoja_densa_N.jpg`: un cuadro cada ~0.33 s, para ver **animaciones de texto** (cuándo entra cada palabra, cómo sale).
- **Mira las hojas.** Las medidas dicen cómo está hecho; solo tus ojos dicen qué dice el texto, qué tipografía es y cómo se anima.

### Qué trae `receta.json`

| Campo | Qué es |
|---|---|
| `video` | Duración, resolución, fps, si trae audio |
| `cortes`, `tomas[]` | Cortes de escena (ffmpeg `select='gt(scene,0.28)'`) y por toma: inicio, fin, duración |
| `ritmo` | Duraciones, mediana, mín/máx y `tendencia` (`acelera`, `frena`, `estable`) |
| `audio` | `bpm` estimado (envolvente de onsets + autocorrelación), `confianza` y `cortes_en_beat` (qué fracción cae en el beat o en el medio beat, contra el azar) |
| `tomas[].color`, `look` | Luma, contraste, saturación, temperatura y una etiqueta (oscuro/claro, cálido/frío…) |
| `tomas[].movimiento` | `quieta`, `en mano`, `paneo hacia…`, `zoom in/out`, con velocidad |
| `tomas[].zonas_texto` | **Solo una pista** de dónde hay texto estable en pantalla (arriba/centro/abajo); con cámara fija también marca fondo detallado |

Límites: el BPM es una estimación (confianza baja = poco pulso claro, desconfía); tomas de menos de ~0.25 s salen como "sin datos" de movimiento; la detección de escena no ve fundidos suaves, solo cortes marcados.

## 2. De la receta a `tomas.json`

### Ritmo → `tomas[].dur`
- Usa la **mediana** de duraciones como duración base y respeta la `tendencia`: si acelera, empieza con tomas largas (1.5-2.5 s) y acórtalas hacia el final.
- Si `cortes_en_beat` dice que sí cae en el beat, usa la música del usuario (o una generada, ver `higgsfield.md`), mide su pulso con `python scripts/beat.py musica.mp3 --cortes N --cada K` y pon las duraciones como **múltiplos del beat** (`60 / BPM` s; a 120 BPM, 0.5 s); el script entrega las `dur` ya alineadas. Si no, no te obsesiones con el beat.
- Duraciones menores a 0.5 s necesitan material con acción clara (un gesto, un movimiento); a 30 fps una toma de 0.2 s son 6 cuadros.
- El reel de referencia suele ser más corto (7-15 s): copiar su duración está bien, y `duracion.py --objetivo` ayuda a cuadrarla.

### Look → `estilo`
| La receta dice… | Propón |
|---|---|
| Oscuro, contraste alto, cálido | `color: "cine"`, viñeta 0.25-0.35 |
| Luz media, saturación media, neutro | `color: "natural"` |
| Muy saturado y cálido | `natural` con `acercamiento` suave; no subas más la saturación del material |
| Tomas con `zoom in` en la mayoría | `acercamiento: 0.03-0.05`, `alternar: false` |
| Paneos y movimiento intencional | `estabilizar: false` en esas tomas |
| Cortes duros todo el reel | `transiciones: "corte"` |
| Destellos o fundidos en los cortes (míralo en la hoja densa) | lista con `destello_blanco` / `fundido_negro` / `fundido_cruzado` |
| Tomas lentas de acción | `velocidad: 0.5` por toma (ver límites abajo) |
| El cliente o la referencia usan un LUT conocido | `color: "lut:..."` con un LUT propio; no copies un LUT ajeno |

Detalle de cada opción y cadenas de ffmpeg: `references/estilos.md`. La receta da **medidas**, no la fórmula exacta: ajusta a ojo contra la referencia y contra el material real.

### Capas → `capas[]`
Mira las hojas y anota en palabras, para cada texto:
- **Tipografía:** serif o sans, peso (fino, normal, negrita), caja (MAYÚSCULAS, minúsculas, capitular), tamaño relativo, color. Elige una fuente **similar y con licencia** (las empaquetadas en Hyperframes sirven); no hace falta la misma.
- **Animación**, con cómo construirla en Hyperframes (detalle en `motion-graphics.md`):
  - *palabra por corte:* una palabra grande que cambia en cada corte; una capa por palabra o una capa con palabras temporizadas al corte (`toma:N`);
  - *máquina de escribir:* los caracteres aparecen uno a uno (opacidad escalonada por letra, o ancho enmascarado), con cursor opcional;
  - *máscara:* las palabras suben desde una máscara con `overflow: hidden`;
  - *carrusel de recortes:* fotos o recortes que se deslizan en fila (`x`) sobre un plano fijo;
  - *mosaico o collage:* celdas que aparecen con escalonado hasta armar una rejilla.
- **Posición:** arriba, centro, abajo; respeta la zona segura (y 288-1248, x 120-780; ver `diseno-textos.md`) aunque la referencia no lo haga.
- **Cuándo entra:** en el corte, en el beat o al final de la toma.

### Estructura
Identifica y copia el esqueleto, no el contenido: **gancho** (los primeros 1-2 s: qué promete o muestra), **desarrollo** (cómo escala el ritmo, qué cambia entre bloques) y **cierre** (logo, frase, CTA, fondo claro u oscuro). Mapea cada parte a capas con `desde`/`hasta` (`toma:N`, `fin+3.5`).

## 3. Qué no se puede imitar (y decírselo al usuario)

Antes de empezar, dile al usuario **qué se puede replicar con su material y qué no**. Lo habitual:

- **Cámara lenta real:** necesita grabar a 60 fps o más. Con material a 30 fps, `velocidad: 0.5` (con `interpolar: true`) simula el efecto, pero se ve más "suave" que real y puede dejar artefactos; avísalo.
- **Macro (primeros planos extremos):** necesita tomas cercanas ya grabadas; no se logra ampliando una toma abierta (se ve borroso). Pídele que grabe esos planos o usa los más cercanos que haya.
- **Recortes de platillos o productos sobre fondo limpio:** necesitan quitar el fondo. Se puede con Higgsfield (`remove_background`) u otra herramienta de recorte; sin eso, no prometas ese efecto.
- **Tipografías propias de la referencia:** se usa una similar con licencia.
- **Música de la referencia:** nunca; se pone la del usuario, una con licencia o una generada.
- **Efectos de edición exóticos** (distorsiones, glitch, 3D): solo si Hyperframes tiene un bloque (`npx hyperframes catalog`) o el usuario acepta una versión simplificada.
- **Material equivalente:** la referencia puede tener 17 tomas distintas y el usuario solo 5 clips; en ese caso reduce el número de cortes o reutiliza clips con ventanas distintas (no casi iguales).

## 4. Ejemplos de patrones (descritos, sin cuentas)

1. **Cortes al beat con una palabra por corte.** Tomas de ~0.3-0.5 s sobre música con pulso claro, y una frase de tendencia ("this is your sign to book…") donde cada corte trae **una palabra** en grande, sans en mayúsculas, centrada. En `tomas.json`: duraciones múltiplos del beat y una capa de texto por palabra (`desde: "toma:N"`, `hasta: "toma:N"`), o una capa con las palabras temporizadas.
2. **Carrusel de recortes sobre un plano fijo con titular serif arriba y abajo.** Un plano estático de fondo; recortes del producto que se deslizan en fila; un titular serif grande arriba y una frase abajo. En `tomas.json`: una toma larga, `estilo.acercamiento: 0`, una capa `motion` con los recortes (requiere quitar el fondo) y dos capas de texto o una con `posicion: "libre"`.
3. **Cámara lenta de acción con look oscuro.** Una toma de un gesto (verter, saltear, servir) a cámara lenta, con negros profundos y luces cálidas; casi sin texto. En `tomas.json`: `color: "cine"`, `vineta` 0.3, `velocidad: 0.5` por toma, pocas capas. Necesita material grabado a 60 fps o más para verse como el original.
4. **Mosaico que se arma y luego cortes macro rápidos.** Primero una rejilla de celdas que aparecen una a una hasta formar el mosaico, y después cortes rápidos de planos muy cercanos. En `tomas.json`: una capa `motion` de rejilla en las primeras tomas (cada celda es un cuadro de las tomas del usuario) y tomas cortas (0.3-0.5 s) con los planos más cercanos; sin macro real, usa los más cerrados que existan.
5. **Cierre en fondo claro con logo fino y frase que se escribe sola.** Después de las tomas, fondo claro con el logo en trazo fino y una frase corta que aparece letra por letra. En `tomas.json`: una capa `cierre` (`fin-0.5` → `fin+3.5`) con fondo propio claro, `contenido.logo` y la frase como texto con efecto de máquina de escribir.

## 5. Cierra el ciclo con el usuario

Al terminar, di en tu mensaje: qué de la referencia se replicó (ritmo, estructura, tipo de animación), qué se **adaptó** (otra fuente, otra música, tomas más largas) y qué **no se pudo** (por qué), y recuerda los pendientes de siempre (contacto, música, logo, marcas de terceros).
