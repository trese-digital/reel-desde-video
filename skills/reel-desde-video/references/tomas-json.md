# `tomas.json` — la configuración del reel

Todo lo que define el reel vive en este archivo: las **tomas**, el **estilo** (el look) y las **capas** (textos, motion graphics, logo, cierre). Los scripts no traen nada fijo: si falta `estilo` o un campo, el valor es **neutro** (sin color, sin acercamiento, sin viñeta, transiciones en corte, sin grano). Si el cliente pide un cambio, se edita aquí y se re-corre el paso afectado.

Ejemplo completo: `ejemplos/tomas.ejemplo.json` (apertura de una tienda genérica).

## Estructura

```json
{
  "videos": "videos", "fps": 30, "salida": { "ancho": 1080, "alto": 1920 }, "musica": "assets/musica.mp3",
  "estilo": { "color": "natural", "estabilizar": true, "acercamiento": 0.03, "alternar": true,
              "vineta": 0.15, "transiciones": "auto", "grano": 2 },
  "tomas": [ { "video": "fachada.mp4", "inicio": 4.0, "dur": 2.0 } ],
  "capas": [ { "id": "gancho", "tipo": "texto", "desde": "toma:0", "contenido": { "lineas": ["Ya llegamos"] } } ]
}
```

## Campos de nivel superior

| Campo | Qué es | Por defecto |
|---|---|---|
| `videos` | Carpeta con los originales (relativa a la carpeta de `tomas.json`) | `videos` |
| `fps` | Cuadros por segundo de la salida | 30 |
| `salida.ancho/alto` | Tamaño final | 1080 × 1920 |
| `musica` | MP3/WAV; si falta, el reel sale **mudo** | — |
| `estilo` | El look (ver abajo y `references/estilos.md`) | neutro |
| `tomas` | Lista de tomas | requerido |
| `capas` | Lista de capas de texto/motion/logo/cierre (ver abajo) | sin capas |
| `marca` | Opcional y libre (colores, fuentes del cliente); los scripts no la leen: la usan tus propias plantillas | — |

## `estilo`

| Campo | Valores | Por defecto (neutro) |
|---|---|---|
| `color` | `"ninguno"` · `"cine"` · `"natural"` · `"lut:ruta/archivo.cube"` | `ninguno` |
| `estabilizar` | `true` / `false` (global; cada toma lo puede sobreescribir) | `false` |
| `acercamiento` | 0 a 0.08 (0 = sin acercamiento; 0.04 = 4 % por toma) | 0 |
| `alternar` | `true`: las tomas impares se alejan en vez de acercarse | `false` |
| `vineta` | 0 a 0.5 (0 = sin viñeta) | 0 |
| `transiciones` | `"corte"` · `"auto"` · lista `[{"antes_de_toma": i, "tipo": ..., "dur": s}]` | `corte` |
| `grano` | Intensidad del grano fino (0-20); lo lee `exportar.py --tomas` | 0 |

Tipos de transición: `fundido_negro`, `fundido_cruzado`, `destello_blanco`, `corte`. `"auto"` = fundido a negro al inicio de la 1.ª, 3.ª, 5.ª… capa de **texto** anclada a una toma (sin contar la que empieza en la toma 0) y de la última. Detalle de cada look y cadena de ffmpeg en `references/estilos.md`.

## `tomas[]`

| Campo | Qué es | Por defecto |
|---|---|---|
| `video` | Archivo dentro de `videos` | requerido |
| `inicio`, `dur` | Segundo dentro del original y duración **en el reel** | requerido |
| `cx` | Centro horizontal del recorte 9:16 (0-1), para videos horizontales | 0.5 |
| `estabilizar` | Sobreescribe `estilo.estabilizar` (p. ej. `false` en un travelling) | el global |
| `velocidad` | 0.5 = cámara lenta, 2 = rápido (con `setpts`). Se leen `dur × velocidad` s del original | 1 |
| `interpolar` | `true` con `velocidad` < 1: genera cuadros intermedios (`minterpolate`; lento pero más suave) | `false` |
| `zoom` | Acercamiento propio (0-0.08; negativo = aleja); sobreescribe `estilo.acercamiento` | el global |
| `color` | Sobreescribe `estilo.color` para esta toma | el global |
| `nota` | Por qué se eligió (para quien edite después) | — |

## `capas[]`

Una capa es cualquier cosa que se dibuja encima del fondo: un rótulo, una etiqueta de precio, un contador, un logo animado, un cierre. `generar_hyperframes.py` crea **una sub-composición por capa** en `compositions/<id>.html` (esqueleto sin diseño, con los tiempos correctos).

| Campo | Qué es | Por defecto |
|---|---|---|
| `id` | Identificador único (empieza con letra; letras, números, `-`, `_`). Es el nombre del archivo | requerido |
| `tipo` | `texto` · `logo` · `motion` · `cierre` · `libre` (orienta tu diseño; el esqueleto es el mismo) | `texto` |
| `desde`, `hasta` | Cuándo aparece (ver tiempos abajo) | `desde` requerido; `hasta` sigue a la toma si `desde` es `toma:N` |
| `contenido` | Objeto libre: `lineas`, `nombre`, `precio`, `cta`, `contacto`, `logo`…; lo que haga falta | `{}` |
| `posicion` | `zona_segura` · `abajo` · `centro` · `libre` (punto de partida del contenedor) | `zona_segura` (`libre` en `motion` y `libre`) |
| `nota` | Intención de diseño o nota para quien edite | — |

**Tiempos** (`desde` / `hasta`):

- número = segundos del reel (`3.5`);
- `"toma:N"` = coincide con la toma N (en `desde`: su inicio; en `hasta`: su fin);
- `"toma:N+"` = en `hasta`, hasta el fin de las tomas (para un remate);
- `"fin"`, `"fin+3.5"`, `"fin-0.5"` = relativo al fin de la última toma. Un cierre típico: `"desde": "fin-0.5", "hasta": "fin+3.5"`.

**Contenido:** las claves que empiezan con `logo` y apuntan a un archivo se copian a `assets/` y se insertan como imagen; los textos y las listas salen como texto plano (`<p data-campo="clave">`); los textos también quedan como variables de composición (se pueden cambiar al renderizar). Todo lo demás se guarda como datos en texto.

## Reglas

- **Cuadros:** los inicios de cada toma se redondean sobre la suma acumulada de duraciones (`round(suma × fps)`, la mitad hacia arriba), no toma por toma: 16 tomas de 0.25 s a 30 fps miden exactamente 4.000 s (120 cuadros, repartidos 8/7) y cada corte queda a ≤ medio cuadro de su tiempo exacto. `duracion.py` reporta los cuadros y avisa de tomas de menos de 3 cuadros.
- **Cortes al beat:** `python scripts/beat.py musica.mp3 --cortes N --cada K` mide BPM, confianza, fase (primer beat, en segundos) y beats, y sugiere `dur` para N tomas de K beats (la primera arranca en 0 y termina en el beat K; el resto mide K beats), con `--json` para leerlo desde código. Pega las `dur` en `tomas[]`.
- **Duración del reel** = suma de las tomas, o más si una capa se extiende después de la última toma (un cierre `fin-0.5` → `fin+3.5` suma 3.5 s). `python scripts/duracion.py tomas.json --objetivo 20` la calcula y dice cómo llegar a la duración pedida.
- `procesar_tomas.py` extiende el fondo con la última toma congelada (con el acercamiento lento, si lo hay) lo que las capas se extiendan, para que nunca quede sobre negro.
- Los índices de tomas (`toma:N`, `antes_de_toma`, `--solo`) empiezan en 0.
- `videos`, `musica`, los `lut:` y las rutas de `logo*` son relativas a la carpeta de `tomas.json` (las absolutas también valen). El fondo procesado se espera en `assets/fondo.mp4`.
- Un texto cabe si tiene máximo ~5 palabras por línea: corta frases, no reduzcas la letra.
- El formato anterior (`textos`, `cierre`, `posicion_textos`) ya no existe: los scripts lo rechazan con un mensaje.
