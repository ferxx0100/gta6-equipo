# Edición automática de clips: Drive, Claude y ElevenLabs

Última actualización: 4 de diciembre de 2026. Este archivo no se publica (`docs/` está en `.vercelignore`).

## Cómo encaja con la estrategia (leer primero)

La estrategia del canal (`REDES` en `index.html` y `CONTEXTO.md`) manda sobre esta guía:

- **ElevenLabs no está aprobado para GTA 6** (Fernando, 1 de diciembre). Scribe solo se probó. No se usa en la ruta diaria hasta que Fernando lo apruebe.
- **Los clips diarios no llevan texto en español quemado** desde la semana 2 (desde el clip del miércoles 9). Solo "GTA 6", el lugar y números. Por eso `--subs` **no** es para los clips: los subtítulos grandes solo sirven para cortos de texto o para revisar.
- **El clip diario dura menos de 40 s y lleva la voz de Fernando.** `editar_clip.py` limpia pausas, color y volumen del material crudo (tomas del clip y del video largo). No escoge momentos ni hace el clip final.
- **Cortos de solo texto** (10 a 30 s, máximo 3 por semana, pendiente de aprobar en la junta del jueves 10): se arman con `armar_corto.py` a partir de una ficha con tramos y textos, sin audio del juego.

## Subtítulos del juego más grandes (5 de diciembre de 2026)

Lo único que se edita en los clips es el tamaño de los subtítulos: los de GTA 6 salen muy chicos, sobre todo en vertical.

1. **Al grabar (lo mejor):** en el juego, Pausa > Ajustes > pestaña IU > Subtítulos: "Todos" (no "Solo misiones", para que salgan también en los eventos de la calle) y Tamaño "Grande". Las guías no coinciden en cuántos tamaños hay; se usa el más grande.
2. **Clips ya grabados con letra chica:** `herramientas/subs_juego.py` lee los subtítulos del juego con OCR (Tesseract en español) y los guarda en `.srt`. Luego `editar_clip.py --subs` los vuelve a escribir grandes (Inter Black, blancos con contorno), debajo del cuadro del juego en vertical, con la frase completa como en el juego.

```bash
python3 herramientas/subs_juego.py crudo.mp4 juego.srt
python3 herramientas/editar_clip.py crudo.mp4 listo.mp4 --subs juego.srt
```

Es el texto exacto del juego: no se transcribe y no usa ElevenLabs. En la prueba con el clip del choque leyó 35 subtítulos casi sin errores (uno: "lienes" por "Tienes"); conviene una revisión rápida del `.srt` antes de armar. El texto propio del canal sigue siendo solo "GTA 6", el lugar y números.

Necesita Tesseract: `apt-get install -y tesseract-ocr tesseract-ocr-spa`.

## Cortos de texto: `armar_corto.py`

```bash
python3 herramientas/armar_corto.py ficha.json crudo.mp4 corto.mp4
```

La ficha dice qué tramos del crudo usar y el texto de cada uno (ver el encabezado del script). Hace el mismo color que `editar_clip.py`, vertical 1080x1920 con fondo desenfocado, texto grande arriba y una pista de audio en silencio (quien publica pone un sonido de la biblioteca de la red). Avisa si dura fuera de 10 a 30 s y recorta los tramos que pasen del final del crudo.

Opciones de la ficha:

- `estilo`: `caja` (por defecto, aprobado el 5 de diciembre: texto oscuro en caja aqua), `clave` (blanco con la palabra entre `*asteriscos*` en aqua) o `doble` (frase grande y línea chica en aqua, con `sub`). Cada texto entra con un salto corto.
- `look`: color, igual que `--look` de `editar_clip.py`.
- `zoom`: agranda el cuadro del juego (1.3 por defecto). Un tramo puede llevar `"zoom": 1.0` cuando un aviso del juego en la orilla es la prueba del dato.

## Color: looks

Después de la corrección medida se aplica un look (`--look` en `editar_clip.py`, `look` en la ficha):

- `natural`: solo la corrección y nitidez (el de antes).
- `vivo` (por defecto): curva en S suave, más color en lo que viene apagado, nitidez adaptable.
- `cine`: S más fuerte, sombras frías y luces cálidas.
- `punch`: S fuerte, mucho color, un poco más cálido.

Aprobado el 5 de diciembre: `vivo` (por defecto).

## Música

Ver `musica-y-monetizacion.md`. Resumen: la música nunca va quemada en el archivo; se agrega en cada app desde su biblioteca. La del juego (radio y original) nunca.

Primera prueba (4 de diciembre): "El gym de GTA 6 te da un tatuaje", 23.5 s, con el clip del gimnasio. Todos los datos se ven en pantalla en el crudo: 10 repeticiones de press de banca, 12 dominadas, 5 de peso muerto, "Fuerza", "Rutina completada, nivel 4/4" y el aviso del tatuaje nuevo en los estudios. Es borrador: no se marca nada en el tablero.

## Qué hace

Un clip crudo que se sube a Drive sale listo para redes, sin abrir un editor:

1. **Quita las pausas.** Mide cada décima de segundo cuánto se mueve la imagen y cuánta voz hay. Corta los tramos donde casi nada se mueve (personaje parado, menús, mapa) o hay silencio, **siempre que nadie esté hablando**: la voz se protege medio segundo antes y después, así nunca corta a media frase aunque la cámara esté quieta. Si entre dos cortes queda un pedazo de menos de 2 s, los une para que no se vea como tirón. Si justo antes de una pausa se abre el mapa o un menú, el corte empieza ahí para que no quede un destello. Los cortes caen en la rejilla de cuadros, y el audio se corta exacto a la muestra para que no se adelante.
2. **Corrige el color.** Mide 96 cuadros de cada clip (histograma real) y ajusta:
   - el negro real pasa a negro; el blanco solo se estira si viene apagado (el juego casi siempre ya llega al blanco);
   - levanta los tonos medios si el clip viene oscuro, solo a medias, para respetar atardeceres y noches;
   - sube la saturación solo si viene lavada, y agrega un poco de nitidez;
   - antes de aplicar, simula la corrección en los cuadros medidos y la suaviza hasta que ningún cuadro queme más del 1 % de la imagen.
3. **Subtítulos grandes (solo si se aprueba ElevenLabs, y no para clips).** ElevenLabs (Scribe) transcribe el diálogo con el tiempo de cada palabra. El script arma frases cortas en mayúsculas, con contorno negro, como 5 veces más altas que las del juego. En vertical van debajo de la imagen del juego.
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
- Aprobación de ElevenLabs para GTA 6 (hoy no está aprobado). Si se aprueba, el plan gratis dijo "ocupado" durante unos 20 minutos.
- Recortar a 45-60 s para vertical (escoger los mejores momentos) es decisión editorial: el script quita pausas, no escoge momentos.

## Reglas

- Nunca se borra el clip crudo: el editado es un archivo nuevo.
- Las pausas se cortan por silencio e imagen quieta, no por contenido. Revisa el `.json` si un corte se ve raro y ajusta `--pausa`.
- La música del juego va en cero desde los ajustes (regla del canal); el script no la quita.
