# Criterios para elegir tomas

## Cómo leer las métricas (`ventanas.csv`, `afinar_toma.py`)

| Métrica | Qué mide | Cómo leerla |
|---|---|---|
| `nitidez` | Detalle fino (varianza del Laplaciano) en la zona central, relativa al percentil 90 de todo el material | ~1 o más = nítida; < 0.5 = suave o barrida |
| `nitidez_p10` | Los peores cuadros de la ventana | Si es mucho menor que la media, hay un barrido o desenfoque a mitad de la toma |
| `sacudida` | Cambio brusco del movimiento de cámara entre cuadros | Menos es mejor; > ~5 se nota a ojo, y vidstab ya no la rescata |
| `mov` | Cuánto se mueve la cámara en promedio | Bajo = plano fijo; alto = paneo o caminata |
| `brillo` | Media de luz (0-255) | < 60 es oscura; se castiga |

El `puntaje` combina todo: premia nitidez media y mínima y castiga sacudida, movimiento, poca luz, quemados y videos horizontales. Úsalo como **filtro de calidad**, no como guion.

## Toma buena y toma mala

**Buena:** nítida de principio a fin (p10 cercano a la media), cámara quieta o con movimiento suave y a propósito, acción visible en menos de medio segundo, sujeto bien expuesto.

**Mala:** barrida o desenfocada al inicio o al final, sacudida alta, contraluz quemado, tapada por una mano o por gente, o que solo luce como miniatura. Las miniaturas mienten: revisa las hojas a media resolución nativa.

## Qué contar con ellas

- **Prefiere acción sobre objetos quietos.** Atender, mostrar, armar, empacar, entregar: gente haciendo algo vende más que un montón de objetos quietos. Los objetos quietos (estantes, hielo, latas, telas con patrón) puntúan alto por textura pero no cuentan nada.
- **Una toma por idea.** Gancho con lo más atractivo o sorprendente; luego bloques de 1-3 tomas por tema; remate con un plano amplio (equipo completo, lugar, resultado).
- **Duración 1.5-2 s por toma.** Si hay música, usa múltiplos del beat (0.5 s a 120 BPM).

## Horizontales

Al recortar un horizontal a 9:16 se pierde ~45 % de resolución, y si venía de WhatsApp queda en ~324 px de ancho. Úsalos solo para planos cerrados o quietos (un logo bordado, un plato) y ajusta `cx` (0-1) para centrar el recorte en lo importante. El ranking ya los castiga.

## Travellings (movimiento de cámara a propósito)

Un paneo sobre una mesa o un recorrido es bueno, pero vidstab lo trata como sacudida y mete un zoom enorme que deja la toma oscura y borrosa. Márcalas con `"estabilizar": false`.

## Qué evitar

- **Marcas ajenas:** latas de cerveza o refresco, logos de terceros. Salen nítidos y puntúan alto, pero déjalos fuera salvo que el cliente lo pida (publicidad de alcohol tiene reglas propias en Meta y TikTok).
- **Menús, pizarrones y precios de otros negocios, y pantallas con el logo de otro lugar.** Si salen legibles bajo un rótulo como "Conoce el menú", parecen del cliente. Descarta la toma, recórtala con `cx` o anótala en la entrega.
- **Caras de personas que no son del negocio** (sin permiso) y pantallas con información personal.
- **Tomas casi iguales seguidas.** No uses dos ventanas del mismo clip que se vean casi iguales (p. ej. dos "apisonados" a 4 s de distancia): se nota repetido. Si `analizar_cuadros.py` da ventanas vecinas del mismo clip, elige solo una; para repetir un clip, que las tomas muestren cosas distintas.
- **Material oscuro o con la lente sucia:** ningún filtro lo arregla.

## Flujo recomendado para elegir

1. `analizar_cuadros.py` y mirar el top del ranking.
2. `hojas_revision.py` y elegir a ojo lo que cuenta la historia.
3. `afinar_toma.py` en las tomas buenas pero inestables, para mover el inicio medio segundo.
4. Escribir `tomas.json` y volver a `hojas_revision.py --tomas tomas.json` para ver las "ACTUAL n" juntas.
