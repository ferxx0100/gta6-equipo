# Instrucciones para Claude en este repo

- Antes de cambiar algo, lee `CONTEXTO.md`: ahí están el equipo, los papeles, las horas, las reglas, las decisiones y lo pendiente.
- Escribe en español de México, con frases cortas y bien puntuadas.
- Diseño aprobado por Fernando: fondo blanco, fuente Inter, títulos y etiquetas en mayúsculas con letras espaciadas, acento azul `#257de0`, rojo `#c8382c` solo en reglas. Nunca serif ni cursiva, ni números decorativos grandes.
- Color (pedido de Fernando, 2 de diciembre de 2026): cada persona y cada tipo de tarea tiene su color, en recuadros con fondo claro del mismo tono. Personas: Emiliano verde azulado, Fernando azul, Hugo naranja, Claude gris. Tareas: Cuentas y voz índigo, Grabar rosa, Clip morado, Video largo verde, Junta ámbar. Los colores están en las clases `.k-*` y `.p-*` de `index.html`.
- El sitio es público. Nunca pongas contraseñas, tokens, teléfonos ni correos en `index.html` ni en `api/`. `CONTEXTO.md`, `CLAUDE.md` y `docs/` no se publican (están en `.vercelignore`).
- Los únicos nombres del tablero son Emiliano, Fernando y Hugo. Todas las tareas de personas se escogen (decisión del 2 de diciembre de 2026); solo las de Claude son fijas.
- Cada martes:
  1. Actualiza `PLAN` y `STEPS` en `index.html` (bloque `CONTENIDO DE LA SEMANA`).
  2. Actualiza `WEEK`, `PREFIX` (`semana-N/`) y `TASKS` en `api/tareas.js`.
  3. Guarda el PDF del plan en `docs/`.
  4. Agrega las decisiones nuevas al historial de `CONTEXTO.md`.
  5. Commit y push a `main`; Vercel publica solo.
- Después de publicar, prueba `https://gta6-equipo.vercel.app/api/tareas` y la página en celular.
