# Instrucciones para Claude en este repo

- Antes de cambiar algo, lee `CONTEXTO.md`: ahí están el equipo, los papeles, las horas, las reglas, las decisiones y lo pendiente.
- Escribe en español de México, con frases cortas y bien puntuadas.
- Diseño (pedido de Fernando, 2 de diciembre de 2026): **Hex Records**, parecido al panel de HEX (`Max-SGR/hex-panel`) pero con acento aqua `#7ee8df`. Fondo oscuro `#0c1011`, Chakra Petch para leer y Orbitron solo en la marca. Etiquetas en mayúsculas con letras espaciadas. Nunca serif ni cursiva, ni números decorativos.
- El color dice el estado, no adorna: gris pendiente, ámbar en proceso, aqua terminada, rojo atrasada (clases `.s-*`). Los tipos de tarea solo llevan un punto de color (`.k-*`) y las personas su color en el nombre (`.p-*`). Un botón principal claro por tarjeta; lo demás va como enlace.
- Navegación (3 de diciembre de 2026): barra de pestañas abajo. GTA 6: Plan (la semana día por día, con el clip y el lugar), Clips (qué grabar, ubicaciones y voz), Tareas, Registro y Más (historial y guías). IA y Finanzas: Plan, Tareas, Registro y Más. Tareas es una sola lista por canal (4 de diciembre de 2026): primero "Tuyas", luego "Sin dueño", y abajo, plegados, "Trabajos fijos" (los papeles) y "Lo que tiene el equipo". Cada tarea tuya tiene un solo botón con el siguiente paso (Empezar en ámbar, Terminar en aqua); lo demás va como enlace. La semana día por día sale de `SEMANA`.
- El sitio está protegido con la clave del equipo (variable `EQUIPO_CLAVE` en Vercel; `middleware.js` la pide). Aun así, nunca pongas contraseñas, tokens, teléfonos ni correos en el código. `CONTEXTO.md`, `CLAUDE.md` y `docs/` no se publican (están en `.vercelignore`).
- Los únicos nombres del tablero son Emiliano, Fernando y Hugo. Todas las tareas de personas se escogen; solo las de Claude son fijas.
- Por ahora solo se muestra GTA 6 (pedido de Fernando, 4 de diciembre de 2026): `VISIBLES` en `index.html`. IA y Finanzas siguen guardados; para regresarlos, agrégalos a `VISIBLES`.
- Cada clip tiene una ruta (4 de diciembre de 2026): Grabado, En Drive y cada red donde se sube, en el orden de `RUTAS` (bloque de contenido de `index.html`; hay ruta `vertical`, `corto` y `largo`). Cada etapa se marca sola con la acción `clip` (valor `<etapa>-si` o `<etapa>-no`; las etapas válidas están en `ETAPAS_CLIP` de `api/_motor.js`). Se guarda como registro `clip`, nunca se borra, y "Deshacer" agrega otra marca. Las marcas viejas (`grabado`, `subido`, `pendiente`) se siguen leyendo: "subido" cuenta como las cuatro redes de los clips. Estados: Por grabar, Grabado, En Drive, En X de N redes y Publicado; Atrasado si pasó su día sin estar en todas sus redes. Cada tarjeta tiene un solo botón con la siguiente etapa; las demás van plegadas en "Ver la ruta". Arriba de Clips, "Dónde está cada clip" muestra la tabla de todo. En los clips de la semana (id `d-AAAA-MM-DD`) también cuentan sus tareas del día, y cada marca cierra las tareas que ya quedaron atrás (Drive cierra tomas y edición; la última red cierra también publicar). El video largo usa id `v-AAAA-MM-DD`. Nunca cambies el `id` de un clip ni el `e` de una etapa que ya se usó.
- Dónde se publica, en qué idioma y qué paga cada red está en `REDES` (bloque de contenido) y sale en Plan. La meta es ganar dinero: el video largo de YouTube es la prioridad; los clips atraen gente.
- Hay tres canales en el mismo sitio (Hex Records): GTA 6, Noticias de IA y Finanzas personales. Están en `api/_canales.js`; cada uno tiene su plan (`api/_plan.js`, `api/_plan-ia.js`, `api/_plan-finanzas.js`) y guarda por separado. Nunca cambies el `prefijo` ni la `bitacora` de un canal que ya tiene datos.
- Cualquiera puede escribir una tarea con "Nueva tarea" (acción `crear`; el título va en el registro, en base64url).
- El Registro (`api/registro.js`) es igual de solo-agregar: nunca borres archivos de `*/bitacora/`. "Eliminar" una entrada (por ejemplo un gasto) agrega una marca `anula`; "Recuperar" agrega `restaura`. Lo eliminado no cuenta en los totales y se ve en "Ver eliminadas".
- El tablero es acumulativo (decisión del 2 de diciembre de 2026):
  - Las tareas que se repiten salen de los "papeles" de `api/_plan.js`. Cada día el papel genera sus tareas y se las asigna a quien lo tiene; si nadie lo tiene, quedan "Por tomar".
  - Nada se borra. Cada acción se guarda como un registro nuevo en Vercel Blob (`registro/`). Una tarea solo sale de la lista cuando la marcan terminada o "no aplica", y pasa al historial.
  - Nunca cambies el `id` de un papel o de una tarea que ya se usó. Para dejar de generar una tarea, usa `hasta`; para una nueva, `desde`.
  - Nunca borres archivos de `registro/` en el almacén.
- Cada martes:
  1. Actualiza `PLAN` y `STEPS` en `index.html` (bloque `CONTENIDO DE LA SEMANA`).
  2. Si cambian las tareas que se repiten, edita `api/_plan.js` con las reglas de arriba. Las tareas de una sola vez van en `UNICAS`.
  3. Actualiza el plan de clips (`SEMANA`, `CLIPS`, `RESERVA` y `VIDEO_LARGO`, en el mismo bloque): sin spoilers de la historia, con lugar, hora del juego, requisito, toma 1, toma 2, qué no mostrar, guion de voz y qué comprobar. Solo secretos que aparezcan en guías publicadas; lo que no coincida entre guías va en "comprobar".
  4. Guarda el PDF del plan en `docs/`.
  5. Agrega las decisiones nuevas al historial de `CONTEXTO.md`.
  6. Commit y push a `main`; Vercel publica solo.
- Después de publicar, prueba la página en celular. Sin sesión, `/api/tareas` debe responder 401.
