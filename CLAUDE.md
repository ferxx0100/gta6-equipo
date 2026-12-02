# Instrucciones para Claude en este repo

- Antes de cambiar algo, lee `CONTEXTO.md`: ahí están el equipo, los papeles, las horas, las reglas, las decisiones y lo pendiente.
- Escribe en español de México, con frases cortas y bien puntuadas.
- Diseño aprobado por Fernando: fondo blanco, fuente Inter, títulos y etiquetas en mayúsculas con letras espaciadas, acento azul `#257de0`, rojo `#c8382c` solo en reglas. Nunca serif ni cursiva, ni números decorativos grandes.
- Color (pedido de Fernando, 2 de diciembre de 2026): cada persona y cada tipo de tarea tiene su color, en recuadros con fondo claro del mismo tono. Personas: Emiliano verde azulado, Fernando azul, Hugo naranja, Claude gris. Tareas: Fuentes azul cielo, Cuentas y voz índigo, Grabar rosa, Clip morado, Video largo verde, Junta ámbar. Los colores están en las clases `.k-*` y `.p-*` de `index.html`.
- El sitio está protegido con la clave del equipo (variable `EQUIPO_CLAVE` en Vercel; `middleware.js` la pide). Aun así, nunca pongas contraseñas, tokens, teléfonos ni correos en el código. `CONTEXTO.md`, `CLAUDE.md` y `docs/` no se publican (están en `.vercelignore`).
- Los únicos nombres del tablero son Emiliano, Fernando y Hugo. Todas las tareas de personas se escogen; solo las de Claude son fijas.
- Hay tres canales en el mismo sitio (Hex Entertainment): GTA 6, Noticias de IA y Finanzas personales. Están en `api/_canales.js`; cada uno tiene su plan (`api/_plan.js`, `api/_plan-ia.js`, `api/_plan-finanzas.js`) y guarda por separado. Nunca cambies el `prefijo` ni la `bitacora` de un canal que ya tiene datos.
- El Registro (`api/registro.js`) es igual de solo-agregar: nunca borres archivos de `*/bitacora/`.
- El tablero es acumulativo (decisión del 2 de diciembre de 2026):
  - Las tareas que se repiten salen de los "papeles" de `api/_plan.js`. Cada día el papel genera sus tareas y se las asigna a quien lo tiene; si nadie lo tiene, quedan "Por tomar".
  - Nada se borra. Cada acción se guarda como un registro nuevo en Vercel Blob (`registro/`). Una tarea solo sale de la lista cuando la marcan terminada o "no aplica", y pasa al historial.
  - Nunca cambies el `id` de un papel o de una tarea que ya se usó. Para dejar de generar una tarea, usa `hasta`; para una nueva, `desde`.
  - Nunca borres archivos de `registro/` en el almacén.
- Cada martes:
  1. Actualiza `PLAN` y `STEPS` en `index.html` (bloque `CONTENIDO DE LA SEMANA`).
  2. Si cambian las tareas que se repiten, edita `api/_plan.js` con las reglas de arriba. Las tareas de una sola vez van en `UNICAS`.
  3. Guarda el PDF del plan en `docs/`.
  4. Agrega las decisiones nuevas al historial de `CONTEXTO.md`.
  5. Commit y push a `main`; Vercel publica solo.
- Después de publicar, prueba la página en celular. Sin sesión, `/api/tareas` debe responder 401.
