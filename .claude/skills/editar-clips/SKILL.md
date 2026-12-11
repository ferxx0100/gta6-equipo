---
name: editar-clips
description: Agente de edición de clips de GTA 6. Revisa la carpeta "clips crudos" de Google Drive, edita cada video nuevo (subtítulos con la tipografía de la referencia "Texto", animaciones de la referencia "Misiones", corrección de color, velocidad, cortes de pausas y acciones largas, y narración con voz de IA), lo sube a "Editados", deja el crudo listo para la papelera y lo programa en Metricool en todas las redes conectadas. Úsala cuando pidan «edita los clips crudos», «revisa clips crudos» o cuando la dispare su tarea programada.
---

# Agente de edición: de "clips crudos" a "Editados" y a las redes

Pedido del dueño de la cuenta (11 de diciembre de 2026): cuando el equipo sube clips a la carpeta de Drive "clips crudos", Claude los edita, los pasa ya editados a "Editados", quita el crudo de "clips crudos" y los publica con Metricool en todas las redes posibles.

**Editado quiere decir las seis cosas:** subtitulado, con corrección de color, con la velocidad ajustada, sin pausas ni acciones muy largas, narrado y con las animaciones de la referencia.

## Reglas que nunca se rompen

Del dueño de la cuenta:
- Nada del estilo del Reel "Misión HULK" ni de la edición "del tigre": sin stickers, sin textos de grito o de cómic ("¡SMASH!", "¡MISIÓN CUMPLIDA!"), sin bip, sin música, sin personajes de otras marcas en los títulos. Nunca uses ese Reel, su proyecto ni su storyboard.
- Lo que sí pidió (11 de diciembre de 2026): subtítulos con la tipografía de "Texto", cortes de pausas y acciones largas, y las animaciones de "Misiones". Solo eso; nada más de la lista de arriba.
- Si dudas si algo entra en ese estilo, no lo pongas.

Del canal (`CLAUDE.md` y `CONTEXTO.md`):
- Sin música del juego ni de fuera. El audio del juego va bajito debajo de la voz y se calla en lo acelerado.
- Sin spoilers sin aviso. Si el clip muestra la historia (misiones, cinemáticas, nombres de personajes de la historia), va `"spoiler": true` (pastilla "SPOILER DE LA HISTORIA" arriba) y el texto de la publicación empieza con el aviso.
- Cinemáticas: solo pedazos cortos, de 3 segundos seguidos como máximo y no más de una quinta parte del video.
- Nada gráfico ni groserías fuertes en los primeros 15 segundos (quitan anuncios). Sangre de cerca, cuerpos o animales comiéndose algo: se cortan.
- El gancho se dice con voz en los primeros 2 segundos.
- Nada de logos (ni el de GTA VI ni el de Rockstar): arriba va el texto "GTA 6".
- Nunca uses un video con la marca de agua de otra app (TikTok, CapCut…). Si un crudo la trae, no lo edites y avísalo.
- Solo datos que se ven en el clip o que salen en guías publicadas. Nada inventado.
- Nunca pongas en el repo ids de Drive, de Metricool, claves, correos ni teléfonos: el repo es público. Las carpetas se buscan por nombre cada vez.

## Las referencias (carpeta "Referencias" de Drive)

- **"Texto" → tipografía de los subtítulos.** La palabra importante va grande, gruesa y sin remates (Inter Display Black), con degradado más fuerte en las puntas (amarillo por omisión). El resto va chiquito y en letra fina (Inter Regular), pegado arriba y abajo de la palabra grande. Sombra oscura suave alrededor, para que se lea sobre cualquier fondo. Cada palabra cae desde arriba, se pasa un poquito y regresa a su lugar como pelota, justo cuando la voz la dice.
- **"Misiones" → animaciones y armado.** El juego llena casi toda la pantalla vertical (caja de 1080×1420, de y=250 a y=1670) y arriba y abajo va el mismo video borroso. Cortes rápidos (cada 1.5 a 4 segundos). Empuje lento de cámara en cada tramo. Lo largo se acelera con estela de movimiento. Flechas rojas que caen y rebotan sobre el lugar al que hay que ir. Acercamiento al mapa cuando se ve el mapa del juego. Narración en segunda persona que te lleva paso a paso ("sales de aquí, hablas con este señor, sigues hasta…").

Todo eso ya lo hace `herramientas/render.py`; tú solo decides qué tramos, qué frases y dónde van las flechas.

## Herramientas (en `herramientas/`)

| Archivo | Qué hace |
|---|---|
| `instalar.sh` | Prepara la nube: Kokoro (voz), faster-whisper (tiempos), espeak-ng y letras Inter. Se puede correr siempre. |
| `analizar.py <video> <carpeta>` | Cortes de escena, partes quietas, pantallas negras, tramos largos y hojas de cuadros con su segundo. |
| `voz.py <carpeta>` | Narración con Kokoro en una sola toma (`voz.wav`) y el tiempo de cada palabra (`tiempos.json`). |
| `render.py <carpeta> [--prueba N]` | Arma el video vertical final (`final.mp4`) y la hoja `revision.jpg` para revisarlo a ojo. |
| `limpiar-crudos.gs` | Apps Script que manda los crudos ya editados a la papelera (ver paso 7). |

`PY=~/.cache/editar-clips/venv/bin/python` y `H=<repo>/.claude/skills/editar-clips/herramientas`. Trabaja en una carpeta nueva del scratchpad por cada video.

## Flujo, por cada corrida

### 0. Preparar
`bash $H/instalar.sh` (tarda poco si ya está). Si falla, lee el error y arréglalo tú.

### 1. Buscar crudos nuevos
1. Con el conector de Google Drive, busca las carpetas por nombre: `mimeType = 'application/vnd.google-apps.folder' and title contains 'crudos'` y `title contains 'Editados'`. Usa la que se llama exactamente "clips crudos" y "Editados".
2. Lista los videos de "clips crudos" (`parentId = '<id>' and mimeType contains 'video/'`), con todas sus páginas.
3. Un crudo ya está editado si algún video de "Editados" lo nombra: `'<id de Editados>' in ancestors and fullText contains '<id del crudo>'`. Esos se saltan.
4. Si no hay nada nuevo, termina sin hacer nada más y sin avisar.
5. Máximo 3 videos por corrida, los más viejos primero. Lo demás queda para la siguiente.

### 2. Bajar
- Si el crudo se comparte por enlace: `curl -sSL -o crudo-1.mp4 "https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t"` y revisa con `ffprobe` que sea video.
- Si no (es privado): `download_file_content` del conector lo guarda en un archivo; cópialo a tu carpeta.

### 3. Mirar y entender
1. `$PY $H/analizar.py crudo-1.mp4 an-1` y lee todas las hojas (`hoja-01.jpg`…) con tus ojos.
2. Entiende qué pasa: misión o lugar, qué hace el jugador, qué se ve que valga la pena, dónde hay pausas, menús, cargas, pantallas de "Moriste", caminatas o vuelos largos y cinemáticas.
3. **Juntar o separar:** crudos subidos juntos que son partes seguidas de lo mismo (misma misión, nombres 1, 2, 3…) van en un solo video. Lo que no tiene que ver va en videos separados.
4. Revisa si es el clip de algún día del plan (`SEMANA` y `CLIPS` en `index.html`). Si sí, usa su guion de voz y su lugar.
5. Si un crudo no sirve (solo menús, se ve otra app, nada que contar), no lo edites: avísalo en el reporte y no lo borres.

### 4. Escribir el plan (`plan.json`)
Copia `ejemplo-plan.json` y llénalo:

- `fuentes`: los crudos, en el orden de la historia. `crudos`: sus ids y nombres en Drive.
- `frases`: la narración. Frases cortas (8 palabras o menos), cada una con su `clave`: la palabra que sale grande. Español de México, en segunda persona, al estilo de "Misiones". La primera frase es el gancho (se dice en los primeros 2 s).
  - Duración: de 30 a 40 segundos. Del 12 de diciembre al 2 de enero, si se publica en jueves o sábado, de 60 a 70 (TikTok paga desde 1 minuto). Lo que pasa del minuto es contenido real, nunca relleno.
  - Kokoro pronuncia mal algunos nombres: `pronuncia` los cambia solo en el audio (ya vienen "Jason" → "Yéison" y "GTA" → "ge te a").
- `tramos`: qué se queda, de qué crudo (`f`) y de qué segundo a qué segundo.
  - **Pausas fuera:** menús, cargas, negros, "Moriste", el jugador quieto, diálogos largos sin acción.
  - **Velocidad:** lo largo que sí sirve (manejar, volar, caminar al lugar) va con `vel` de 2 a 4; nunca más de 4 s seguidos de lo mismo a velocidad normal, salvo acción fuerte.
  - `foco` (0 a 1): dónde está la acción a lo ancho del crudo (la caja vertical toma una franja). `zoom`: `[1.0, 1.05]` por omisión; `[1.0, 1.25]` para acercarse al mapa. `"encuadre": "completo"` muestra el cuadro entero (sirve para el mapa). `"mudo": true` calla el juego en ese tramo.
  - La suma de los tramos (cada uno entre su `vel`) debe cubrir la voz. Si falta, `render.py` lo dice.
- `flechas`: donde la voz dice "aquí", "esta puerta", "este señor". Márcalas en el crudo: `{"fuente": {"f": 0, "t": 32.0, "x": 0.58, "y": 0.42}, "dur": 1.6, "angulo": 70}` (x, y del cuadro del crudo, de 0 a 1; `angulo` es hacia dónde apunta: 90 abajo, 0 derecha).
- `etiqueta`: la línea chica de arriba ("Misión · …" o el lugar). `spoiler`: ver reglas.
- `color`: corrección suave por omisión (contraste 1.08, saturación 1.16, un poco de nitidez). Súbela o bájala si el crudo es muy oscuro o muy lavado.
- `publicacion`: el texto para las redes (con aviso de spoiler si aplica, 3 a 5 hashtags), el título de YouTube (máximo 100 letras) y sus etiquetas.

### 5. Voz, armado y revisión
1. `$PY $H/voz.py <carpeta>`. Escucha los tiempos que imprime. Nunca regeneres una voz que salió bien; solo si cambiaste el texto.
2. `$PY $H/render.py <carpeta> --prueba 8` para ver el arranque; luego `$PY $H/render.py <carpeta>`.
3. Lee `revision.jpg` con tus ojos y revisa:
   - El gancho se oye y se ve desde el primer segundo; ningún cuadro negro.
   - Los subtítulos se leen, no tapan lo importante ni la flecha, y no hay subtítulos ni minimapa del juego (si se ven, sube `recorte_abajo`).
   - Las flechas caen sobre el lugar correcto.
   - Nada gráfico en los primeros 15 segundos.
   - Termina 0.6 s o menos después de la última palabra.
   - Volumen cerca de −14 LUFS y pico de −1 dBFS o menos (lo imprime `render.py`).
4. Si algo falla, corrige el plan y vuelve a armar (máximo 3 veces). Si no queda bien, no lo subas: repórtalo.

### 6. Subir a "Editados"
1. Dentro de "Editados", busca la carpeta del día (`AAAA-MM-DD`, hora de Ciudad de México). Si no existe, créala con `create_file` (`contentMimeType: application/vnd.google-apps.folder`, `parentId` de "Editados").
2. `sha256sum final.mp4` y súbelo con `create_file`: `title` = `titulo_archivo` (`AAAA-MM-DD Tema corto.mp4`), `parentId` = carpeta del día, `contentMimeType: video/mp4`, `disableConversionToGoogleType: true` y `base64Content: "sha256:<hash>:<ruta absoluta de final.mp4>"`.
3. Ponle la descripción con `update_file`: `crudo:<id1> crudo:<id2> · <nombres de los crudos> · editado por Claude el <fecha>`. **Sin esa descripción, el crudo nunca se limpia.**
4. Revisa con `get_file_metadata` que pese lo mismo que `final.mp4`.

### 7. Quitar el crudo de "clips crudos"
- El conector de Drive solo puede borrar lo que él creó; los crudos los sube el equipo. Si `canTrash` es verdadero, usa `trash_file`. Si no, lo hace `limpiar-crudos.gs` cada 15 minutos con la cuenta del dueño (la descripción del paso 6 es la señal).
- Nunca mandes un crudo a la papelera antes de que su video editado esté completo en "Editados".
- Si en una corrida ves un crudo que ya tiene su editado desde hace más de una hora y sigue en "clips crudos", el script no está instalado o falló: dilo en el reporte con los pasos de instalación (están arriba del archivo `.gs`).

### 8. Publicar con Metricool
1. `getBrandSettings`: la marca del canal (la que tiene TikTok, Instagram, Facebook y YouTube). Toma su `blogId` y su zona horaria.
2. `getScheduledPosts` de los próximos 10 días. Va **un clip por día, a las 8 p. m.** (hora de la marca): hoy si faltan más de 60 minutos y no hay otro; si no, el siguiente día libre.
3. El video tiene que tener un enlace público: prueba `curl -sI "https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t"` (debe dar 200 y `video/mp4`). Si no, usa el enlace de Drive (`viewUrl`), que Metricool sube solo si Drive está conectado en Metricool.
4. `createScheduledPost` con todas las redes conectadas de la marca, en una sola publicación:
   - `providers`: `instagram`, `facebook`, `tiktok` y `youtube` (las que tenga conectadas la marca).
   - `text`: `publicacion.texto`. `media`: el enlace del paso 3. `autoPublish: true`.
   - `instagramData`: `{"type": "REEL", "showReelOnFeed": true, "isAiGenerated": true}`.
   - `facebookData`: `{"type": "REEL", "title": <título>}`.
   - `tiktokData`: `{"privacyOption": "PUBLIC_TO_EVERYONE", "autoAddMusic": false, "isAigc": true}` (sin música: regla del canal).
   - `youtubeData`: `{"title": <titulo_youtube>, "type": "short", "privacy": "public", "madeForKids": false, "category": "GAMING", "isAiGeneratedContent": true, "tags": [...]}`.
   - La voz es de IA: se declara en las cuatro redes (regla del equipo para voces sintéticas).
5. Si Metricool da error, no lo repitas a ciegas: léelo, corrige lo que diga y prueba una sola vez más. Si sigue, repórtalo con el error tal cual.
6. Si el crudo es el clip del día del plan y la clave de Claude ya está guardada para el sitio, marca `drive-si` en `/api/estado` (ver `docs/automatizacion-claude.md`). Si responde 401, no insistas. TikTok y las demás redes las marca el equipo cuando salgan publicadas.

### 9. Reporte (corto, en español)
Por cada video: nombre, duración, enlace en "Editados", qué crudos usó, cuándo sale y en qué redes (con el enlace del planificador de Metricool). Luego, lo que no se pudo y por qué (crudo sin servir, error de Metricool, script de limpieza sin instalar). Nada técnico.

## Tarea programada (no está creada)

El 11 de diciembre de 2026 el dueño pidió dejar guardado el agente sin editar todavía. Cuando diga que se active:
- Antes, esta carpeta (`.claude/skills/editar-clips/`) tiene que estar en `main`: las sesiones programadas clonan `main`.
- Crear una tarea programada que abra una sesión nueva en cada disparo, con los conectores **Google Drive** y **Metricool**, de lunes a domingo a las 11:41, 13:41, 15:41 y 17:41 de Ciudad de México (`CRON_TZ=America/Mexico_City 41 11,13,15,17 * * *`): así lo subido antes de las 4 p. m. sale a las 8 p. m.
- Texto de la tarea: «Corre la skill editar-clips del repo gta6-equipo: revisa la carpeta "clips crudos" de Google Drive y sigue `.claude/skills/editar-clips/SKILL.md` de punta a punta (editar, subir a "Editados", dejar el crudo para limpiar y programar en Metricool a las 8 p. m.). Si no hay crudos nuevos, termina sin hacer nada. Al final, un reporte corto en español.»
- Instalar `limpiar-crudos.gs` en script.google.com con la cuenta dueña de las carpetas.

## Lo que falta confirmar
- Que Metricool tome el video desde el enlace de Drive (la primera publicación lo dice).
- Cuántas publicaciones deja el plan de Metricool: el gratis da unas 20 al mes y cada clip va a 4 redes.
- Que el script de limpieza quede instalado.

## Reglas aprendidas
(Cada corrección del equipo se agrega aquí, con fecha.)
