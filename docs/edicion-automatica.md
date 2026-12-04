# Edición automática de clips: Drive, Claude y ElevenLabs

Última actualización: 4 de diciembre de 2026. Este archivo no se publica (`docs/` está en `.vercelignore`).

## Qué hace

Un clip crudo que se sube a Drive sale listo para redes, sin abrir un editor:

1. **Quita las pausas.** Mide cada décima de segundo cuánto se mueve la imagen y cuánta voz hay. Corta los tramos donde casi nada se mueve (personaje parado, menús, mapa) o hay silencio, **siempre que nadie esté hablando**: la voz se protege medio segundo antes y después, así nunca corta a media frase aunque la cámara esté quieta. Si entre dos cortes queda un pedazo de menos de 2 s, los une para que no se vea como tirón. Si justo antes de una pausa se abre el mapa o un menú, el corte empieza ahí para que no quede un destello. Los cortes caen en la rejilla de cuadros, y el audio se corta exacto a la muestra para que no se adelante.
2. **Corrige el color.** Mide 48 cuadros de cada clip (histograma real) y ajusta:
   - el negro real pasa a negro; el blanco solo se estira si viene apagado (el juego casi siempre ya llega al blanco);
   - levanta los tonos medios si el clip viene oscuro, solo a medias, para respetar atardeceres y noches;
   - sube la saturación solo si viene lavada, y agrega un poco de nitidez;
   - antes de aplicar, simula la corrección en los cuadros medidos y la suaviza hasta que ningún cuadro queme más del 1 % de la imagen.
3. **Subtítulos grandes.** ElevenLabs (Scribe) transcribe el diálogo con el tiempo de cada palabra. El script arma frases cortas en mayúsculas, con contorno negro, como 5 veces más altas que las del juego. En vertical van debajo de la imagen del juego.
4. **Formato.** Vertical 1080x1920 (el juego al centro, el mismo cuadro desenfocado de fondo) u horizontal 1920x1080. Audio a -14 LUFS (el volumen que piden YouTube y TikTok), medido en dos pasadas para que la ganancia sea fija y el ambiente no suba más que las voces.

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
3. **ElevenLabs:** transcribe el audio (Scribe). En la prueba del 4 de diciembre, 2.5 minutos costaron **1,365 créditos** (unos 14 centavos de dólar). La estimación previa decía 91: hay que tomar el cobro real. Con un clip diario son unos 41,000 créditos al mes, casi lo mismo que los 50,000 que ya se calcularon para las voces.

## Lo que necesita para correr solo

- **Acceso a los videos.** El conector de Drive solo baja archivos de menos de 10 MB. Los clips (150 a 180 MB) se bajan por enlace, así que la carpeta de clips crudos debe tener "Cualquier persona con el enlace" como Lector.
- **El audio para ElevenLabs.** ElevenLabs lo lee por enlace. Los archivos que Claude sube a una carpeta con enlace lo heredan; si no, alguien del equipo comparte la carpeta.
- **Plan de ElevenLabs.** Con el plan gratis, a veces Scribe dice "ocupado" y hay que reintentar más tarde.

## Lo que salió en la prueba (4 de diciembre de 2026)

- Tres clips crudos de 2.5 a 3 minutos: casa y auto, choque con auto en llamas y gimnasio.
- Dos revisiones independientes (un agente por clip y otro que verifica cada problema). La primera encontró: cortes a media frase en el diálogo, 26 s de personaje parado sin cortar, el mapa como destello, altas luces quemadas, audio que se adelantaba y volumen bajo. La segunda confirmó la sincronía (0 ms) y el diálogo completo, y encontró: picos arriba de -1 dBTP, el menú de pausa del juego, el mapa con su fundido y pausas que el detector por sonido no ve porque el fuego o el motor suenan como voz. Se corrigió: ganancia fija con limitador, el silencio digital siempre se corta, los cortes incluyen los fundidos, y con transcripción la voz se toma de las palabras y no del nivel del audio.
- **Por eso conviene correr siempre con transcripción (`--subs`):** sin ella, el ruido de fondo protege pausas que deberían irse.
- **El clip del gimnasio trae la radio del juego con una canción en inglés.** Scribe transcribió la letra. Rompe la regla de música en cero y puede traer reclamos de Content ID. El script ya no subtitula transcripciones que no estén en español y avisa. Ese clip hay que volver a grabarlo con la radio apagada.
- El conector de Drive solo sube archivos de hasta 10 MB. Un clip vertical de 2.5 minutos pesa unos 80 MB. Falta decidir cómo regresan a Drive (ver pendientes).

## Pendientes

- Cómo sube Claude los clips listos a Drive: con una clave de la API de Drive guardada de forma segura en el ambiente, o subiendo solo los clips cortos (30 a 40 s, que caben en 10 MB con buena calidad).
- Que la carpeta de los audios para ElevenLabs tenga enlace de lector (lo comparte alguien del equipo).
- Plan de ElevenLabs: el gratis dijo "ocupado" durante unos 20 minutos.
- Recortar a 45-60 s para vertical (escoger los mejores momentos) es decisión editorial: el script quita pausas, no escoge momentos.

## Reglas

- Nunca se borra el clip crudo: el editado es un archivo nuevo.
- Las pausas se cortan por silencio e imagen quieta, no por contenido. Revisa el `.json` si un corte se ve raro y ajusta `--pausa`.
- La música del juego va en cero desde los ajustes (regla del canal); el script no la quita.
