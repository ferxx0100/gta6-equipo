# Cómo Claude ve y marca los clips de GTA 6

Última actualización: 4 de diciembre de 2026 (estrategia global). Este archivo no se publica (`docs/` está en `.vercelignore`).

## La idea

La página y Claude leen el mismo estado. Lo que el equipo marca en la página (grabado, en Drive, en cada red) lo ve Claude. Lo que Claude marca sale en la página con su nombre ("Claude"). Nada se borra: cada marca es un registro nuevo.

## Paso 1: crear la clave de Claude en Vercel (lo hace Fernando, una sola vez)

1. En Vercel, abre el proyecto de esta página: Settings, Environment Variables.
2. Agrega `CLAUDE_CLAVE` con una clave larga y al azar (mínimo 16 caracteres; mejor 32 o más). Debe ser distinta de la del equipo.
3. Guarda y vuelve a desplegar (Deployments, el último, "Redeploy").

No la pegues en el chat, en el código ni en una tarea programada.

## Paso 2: darle la clave a Claude sin escribirla

En una sesión de Claude Code en la nube, pide: "Guarda la clave de Claude para gta6-equipo-blue.vercel.app". Claude abre un formulario seguro. Ahí se pega la clave, y la red de la sesión la manda sola en cada llamada a la página. Claude nunca la ve.

Si las tareas programadas corren en otro lado (la app de escritorio o claude.ai), no les pongas la clave en el texto. Primero hay que ver si ese lugar tiene una forma segura de guardar claves.

## Paso 3: qué hace cada tarea programada

- **Lista diaria (7 a.m.):** leer `GET https://gta6-equipo-blue.vercel.app/api/estado?formato=texto`. Decir qué clips van atrasados, qué redes faltan y qué tareas siguen sin dueño. Con eso, armar la lista del día.
- **Revisión de Drive (cuando se apruebe):** si el clip vertical del día ya está en "2 Clips verticales listos", marcarlo:
  `POST /api/estado` con `{"accion":"clip","id":"d-AAAA-MM-DD","valor":"drive-si"}`.
- **Plan del martes:** leer el estado para ver qué clips no se subieron y moverlos a la semana nueva o a reserva.

## Lo que Claude prepara por la estrategia (desde el 4 de diciembre de 2026)

La estrategia completa está en `docs/estrategia-redes-paises-idiomas.md`. A Claude le toca:

- **Martes (plan de la semana):** escoger los temas por lo que se busca en México y en EE. UU. (Google Trends por país, sin la sesión del canal y sin VPN). Agregar 3 cortos nuevos a `CORTOS` (el banco de 15 se acaba el 8 de enero). Del 12 de diciembre al 2 de enero, el guion del jueves y el del sábado trae dos frases más (60 a 70 segundos) para la versión de TikTok de más de 1 minuto.
- **Viernes (guion del video largo):** de 8 a 10 minutos, con capítulos. En `VIDEO_LARGO.traducciones`: título, descripción y capítulos en inglés y portugués. La portada va sin palabras en español.
- **Guía de búsqueda, cada 15 días desde enero:** el guion va en `GUIAS` (id `v-AAAA-MM-DD`, con la fecha del miércoles en que se sube, y ruta `guia`) en el plan del martes de la semana anterior: 5 y 19 de enero, 2 y 16 de febrero. La narración se graba el sábado siguiente.
- **Enero, prueba de TikTok en inglés:** los textos en inglés de 5 cortos por semana, antes del domingo en que se programan (10, 17 y 24 de enero).
- **Competencia por idioma (k):** cuando el equipo pase sus datos (semana del 14 de diciembre y semana del 22 de febrero), sacar k: la mediana de vistas por día de los canales chicos en inglés entre la de los canales chicos en español. Claude se lo da a quien llevó los datos, y esa persona lo anota en Registro como Decisión (Claude no puede escribir en Registro). Claude también lo agrega al historial de `CONTEXTO.md`.
- **Al leer el estado:** desde el 5 de diciembre de 2026, que "Publicar" esté terminada no quiere decir que el clip esté en TikTok. TikTok no tiene permisos: lo sube el dueño de la cuenta y solo cuenta con su propia marca.
- **Nunca:** abrir o manejar cuentas con VPN, ni sugerir comprar cuentas, vistas o seguidores.

## Comprobar qué versión está publicada

`GET /api/version` no pide sesión ni clave y responde `{ "commit": "<7 letras>", "entorno": "production" }`. Después de cada push a `main`, ese commit debe ser el mismo de `main`. Si no, el dominio sigue en un despliegue viejo: en Vercel, Deployments, se promueve a producción el del último commit.

## Lo que puede y no puede hacer Claude

- Puede leer todo el estado de GTA 6.
- Puede marcar etapas de clips (`<etapa>-si` o `<etapa>-no`). Etapas: grabado, drive, shorts, tiktok, reels, facebook, youtube.
- Ve el enlace exacto de GTABase de cada clip que ya lo tiene (`mapas` en el JSON; "Ubicación exacta en GTABase" en el texto). No lo puede poner ni cambiar: lo pega el equipo en la tarjeta del clip. Ojo: `mapas` solo trae lo que pegó el equipo. Algunos clips ya traen su enlace en los datos de la página (`mapa` en `CLIPS`, `RESERVA` o `CORTOS` de `index.html`), y esos no salen en `mapas`. Si un clip no sale ahí, revisa sus datos en el repositorio antes de decir que le falta.
- No puede tomar ni soltar tareas de personas, ni cambiar el Registro.
- Si la clave se filtra, se cambia en Vercel y deja de servir al instante.
