# Edición automática de clips: Drive, Claude y ElevenLabs

Última actualización: 4 de diciembre de 2026. Este archivo no se publica (`docs/` está en `.vercelignore`).

## Qué hace

Un clip crudo que se sube a Drive sale listo para redes, sin abrir un editor:

1. **Quita las pausas.** Corta los tramos en silencio largo y los tramos donde la imagen no se mueve (menús, mapa, pantalla quieta). Deja un poco de aire a cada lado para que no se sienta brusco.
2. **Corrige el color.** Mide 48 cuadros de cada clip (histograma real) y ajusta:
   - el negro real pasa a negro y el blanco real a blanco (recorta como máximo el 0.5 % más oscuro y el 0.3 % más claro, así nada se quema);
   - levanta los tonos medios si el clip viene oscuro, solo a medias, para respetar atardeceres y noches;
   - sube la saturación solo si viene lavada, y agrega un poco de nitidez.
3. **Subtítulos grandes.** ElevenLabs (Scribe) transcribe el diálogo con el tiempo de cada palabra. El script arma frases cortas en mayúsculas, con contorno negro, como 5 veces más altas que las del juego. En vertical van debajo de la imagen del juego.
4. **Formato.** Vertical 1080x1920 (el juego al centro, el mismo cuadro desenfocado de fondo) u horizontal 1920x1080. Audio a -14 LUFS, el volumen que piden YouTube y TikTok.

La herramienta es `herramientas/editar_clip.py` (Python 3 y ffmpeg). Escribe junto al video un `.json` con lo que cortó y cómo corrigió el color, para revisarlo.

## Cómo se usa a mano

```bash
python3 herramientas/editar_clip.py crudo.mp4 listo.mp4 --subs palabras.json
```

Opciones:

- `--formato horizontal` para el video largo de YouTube.
- `--pausa 0.8`: lo mínimo que dura una pausa para cortarla, en segundos. Más alto corta menos.
- `--sin-cortes` o `--sin-color` para saltar un paso.
- `--solo-analisis` para ver qué cortaría y cómo corregiría, sin hacer el video.
- `--subs` acepta el JSON de palabras de ElevenLabs o un `.srt`.

## La ruta automática

1. **Drive:** quien graba sube el clip a la carpeta de la semana ("1 Clips grabados") o a "clips crudos".
2. **Claude** (en una sesión de Claude Code en la nube, ambiente "gta6-equipo", que puede bajar de Drive):
   - baja el clip;
   - saca el audio (mp3 mono, unos 1.2 MB por 2.5 minutos) y lo sube a Drive para que ElevenLabs lo lea;
   - corre `editar_clip.py` con la transcripción;
   - sube el clip listo a "2 Clips verticales listos" y marca la etapa "En Drive" con `/api/estado` (ver `automatizacion-claude.md`).
3. **ElevenLabs:** transcribe el audio (Scribe). Cuesta unos 91 créditos por cada 2.5 minutos de audio (menos de 1 centavo de dólar).

## Lo que necesita para correr solo

- **Acceso a los videos.** El conector de Drive solo baja archivos de menos de 10 MB. Los clips (150 a 180 MB) se bajan por enlace, así que la carpeta de clips crudos debe tener "Cualquier persona con el enlace" como Lector.
- **El audio para ElevenLabs.** ElevenLabs lo lee por enlace. Los archivos que Claude sube a una carpeta con enlace lo heredan; si no, alguien del equipo comparte la carpeta.
- **Plan de ElevenLabs.** Con el plan gratis, a veces Scribe dice "ocupado" y hay que reintentar más tarde.

## Reglas

- Nunca se borra el clip crudo: el editado es un archivo nuevo.
- Las pausas se cortan por silencio e imagen quieta, no por contenido. Revisa el `.json` si un corte se ve raro y ajusta `--pausa`.
- La música del juego va en cero desde los ajustes (regla del canal); el script no la quita.
