# gta6-equipo

Página del equipo del canal GTA 6: el plan de la semana en secciones cortas y el tablero donde cada quien escoge sus tareas.

- Sitio: https://gta6-equipo.vercel.app
- Contexto completo del proyecto: [CONTEXTO.md](CONTEXTO.md)
- Documentos (investigación y planes en PDF): [docs/](docs/)

## Estructura

| Archivo | Qué es |
| --- | --- |
| `index.html` | La página. Cada martes solo cambia el bloque `CONTENIDO DE LA SEMANA`. |
| `api/tareas.js` | Tareas de la semana y guardado de nombres en Vercel Blob. |
| `docs/` | Investigación y planes. No se publican en el sitio. |

## Cada martes

1. En `index.html`, actualizar `PLAN` y `STEPS`.
2. En `api/tareas.js`, actualizar `WEEK`, `PREFIX` (por ejemplo `semana-2/`) y `TASKS`.
3. Guardar el PDF del plan en `docs/`.
4. Hacer push a `main`: Vercel publica solo.
