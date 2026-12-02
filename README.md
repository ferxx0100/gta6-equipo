# gta6-equipo · Hex Entertainment

Página del equipo de Hex Entertainment, con tres canales: GTA 6, Noticias de IA y Finanzas personales. Cada canal tiene su tablero acumulativo de tareas, su historial y su Registro.

- Sitio: https://gta6-equipo-blue.vercel.app
- Contexto completo del proyecto: [CONTEXTO.md](CONTEXTO.md)
- Documentos (investigación y planes en PDF): [docs/](docs/)

## Estructura

| Archivo | Qué es |
| --- | --- |
| `index.html` | La página. Cada martes solo cambia el bloque `CONTENIDO DE LA SEMANA`. |
| `api/_canales.js` | Los canales y dónde guarda cada uno. |
| `api/_plan.js`, `api/_plan-ia.js`, `api/_plan-finanzas.js` | Papeles y tareas que se repiten en cada canal. |
| `api/_motor.js` | Calcula las tareas de cada día con los registros guardados en Vercel Blob. Nada se borra. |
| `api/tareas.js` | API del tablero (`?canal=gta6\|ia\|finanzas`). |
| `api/registro.js` | Registro de cada canal: publicaciones, números, uso de herramientas, gastos, ideas y decisiones. |
| `middleware.js`, `api/entrar.js`, `api/salir.js` | Clave del equipo (`EQUIPO_CLAVE`). |
| `docs/` | Investigación y planes. No se publican en el sitio. |

## Cada martes

1. En `index.html`, actualizar `PLAN` y `STEPS`.
2. Si cambian las tareas que se repiten, editar `api/_plan.js` (sin cambiar ids ya usados).
3. Guardar el PDF del plan en `docs/`.
4. Hacer push a `main`: Vercel publica solo.
