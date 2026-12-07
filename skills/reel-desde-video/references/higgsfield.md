# Higgsfield (opcional): escalar con IA y generar música

Se usa por MCP. Sin cuenta de Higgsfield el flujo funciona igual: `procesar_tomas.py` acepta el video nativo (`preparar_tomas.py`) en lugar del escalado; solo se pierde nitidez extra y la música debe ponerla el usuario.

## Escalar las tomas (Topaz)

1. `python scripts/preparar_tomas.py tomas.json salida/nativo.mp4` — une las tomas a resolución nativa 9:16 (por defecto 576×1024) con el número exacto de cuadros.
2. `media_upload` (MCP) con el nombre y tipo del archivo: devuelve un `media_id` y una URL de subida firmada. **La URL es una credencial: no la guardes ni la pegues en archivos.**
3. `python scripts/subir_higgsfield.py salida/nativo.mp4 "<upload_url>"` — sube con `curl` (`PUT` con `Content-Type` e `If-None-Match: *`). Debe imprimir `HTTP 200`. La subida directa con Python da 403.
4. `media_confirm` con el `media_id`. Si falla, reintenta **una vez** (a veces tarda en reflejar la subida).
5. `upscale_video` con:
   ```json
   {"provider": "topaz", "video_id": "<media_id>", "aspect_ratio": "9:16", "resolution": "1080p"}
   ```
6. `jobs_wait` hasta que termine y descarga el resultado (por ejemplo `salida/escalado.mp4`).
7. `python scripts/procesar_tomas.py tomas.json salida/escalado.mp4 assets/fondo.mp4`.

**Costo observado:** ≈10 créditos por ~25 s de video. No hay cotización previa: avisa al usuario antes de escalar y reporta el costo real al entregar.

## Cuando cambian pocas tomas

No repitas todo el escalado. Escala solo las tomas cambiadas y empálmalas:

```
python scripts/preparar_tomas.py tomas.json salida/nativo-parche.mp4 --solo 3,7
# subir, escalar y descargar el parche (pasos 2-6) -> salida/parche-escalado.mp4
python scripts/empalmar.py tomas.json salida/escalado.mp4 salida/parche-escalado.mp4 --solo 3,7 salida/escalado-v2.mp4
```

`--solo` usa índices base 0 y el parche trae esas tomas en orden ascendente. `empalmar.py` valida que la base tenga todos los cuadros de `tomas.json`, que el parche tenga solo los de `--solo` y que el resultado cuadre.

## Música

`generate_audio` con el modelo `elevenlabs_music_v2_5`:

- instrumental, sin voz;
- ~120 BPM (a 120 BPM un beat dura 0.5 s: toma duraciones de 1.5 y 2.0 s para cortar en beat);
- duración = duración total del reel + 2 s (el fundido de salida la recorta);
- costo observado ≈ 3 créditos.

Descarga el MP3 y apúntalo en `tomas.json` (`"musica"`). Hyperframes aplica el fundido de salida (`data-fade-out`) y `exportar.py` normaliza a -14 LUFS.

## Notas

- Un archivo abierto en el reproductor no se puede sobrescribir en Windows: usa nombres nuevos (`-v2`).
- El escalado con IA mejora bloques de compresión y bordes; un video de WhatsApp sigue viéndose suave. Si la calidad importa, pide los originales del celular.
