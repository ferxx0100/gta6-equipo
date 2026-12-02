# gta6-equipo

Página del equipo del canal GTA 6: el plan de la semana en secciones cortas y el tablero donde cada quien escoge sus tareas.

- Sitio: https://gta6-equipo.vercel.app
- Contexto completo del proyecto: [CONTEXTO.md](CONTEXTO.md)
- Documentos (investigación y planes en PDF): [docs/](docs/)

## Estructura

| Archivo | Qué es |
| --- | --- |
| `index.html` | La página. Cada martes solo cambia el bloque `CONTENIDO DE LA SEMANA`. |
| `api/_plan.js` | Papeles y tareas que se repiten. |
| `api/_motor.js` | Calcula las tareas de cada día con los registros guardados en Vercel Blob. Nada se borra. |
| `api/tareas.js` | API del tablero. |
| `middleware.js`, `api/entrar.js`, `api/salir.js` | Clave del equipo (`EQUIPO_CLAVE`). |
| `docs/` | Investigación y planes. No se publican en el sitio. |

## Cada martes

1. En `index.html`, actualizar `PLAN` y `STEPS`.
2. Si cambian las tareas que se repiten, editar `api/_plan.js` (sin cambiar ids ya usados).
3. Guardar el PDF del plan en `docs/`.
4. Hacer push a `main`: Vercel publica solo.
