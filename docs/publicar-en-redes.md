# Cómo publicar en las cuatro redes: comparación (diciembre de 2026)

**Qué tan seguro es cada dato.** En esta sesión no se pudieron abrir developers.tiktok.com, metricool.com, buffer.com, publer.com, support.google.com ni facebook.com, porque la red no los permite. Casi todo sale del texto que muestra el buscador. Lo que dice "según el vendedor" no está confirmado por la red social.

## Tabla

| Opción | Redes | TikTok personal | Precio (USD al mes) | Equipo sin contraseñas | ¿Claude lo puede manejar? |
|---|---|---|---|---|---|
| **YouTube Studio** | YouTube: Shorts y video largo, con capítulos y traducciones al inglés y al portugués | No aplica | 0 | Sí. Cada quien entra con su rol (Editor o Administrador). | No. No hay conector oficial. |
| **Meta Business Suite** | Reels de Instagram y Facebook desde un solo borrador. También el video largo en la página de Facebook. | No aplica | 0 | Sí, con acceso parcial y permiso de Contenido. | No. No hay conector oficial. |
| **TikTok Studio (web)** | Solo TikTok. Programa de 15 minutos a 10 días antes. | **Dudoso.** Varias guías dicen que el programador solo sale en cuentas Creator o Empresa. | 0 | No. Solo entra el dueño. | No. |
| **Metricool** | TikTok, YouTube (Shorts y largo), Reels de IG y Reels de FB. Importa de Drive. | **Sí**, con publicación automática, según su ayuda. No pone música por API. | Gratis: 20 publicaciones al mes (no alcanza). Starter: 20 a 25 (no queda claro si cubre 5 o 10 marcas). Advanced: 53 a 67, con miembros. Posibles extras por TikTok y YouTube, sin confirmar. | Starter: 1 usuario. Advanced: miembros con roles. Cada red se conecta con OAuth. | **Sí.** Conector oficial en el directorio de Claude. Ya está agregado en la organización, pero falta iniciar sesión. |
| **Buffer** | TikTok, **solo Shorts** en YouTube, Reels de IG y Reels de FB | **Dudoso.** Sus propias páginas se contradicen. | Essentials: 6 por canal (4 canales, 24; 8 canales, 48). Team: 12 por canal (4 canales, 48). | Team: usuarios ilimitados. | **Sí.** Conector oficial en el directorio. |
| **Publer** | Las 4 redes, con video largo de YouTube (según su ayuda) | Sí, según su ayuda. Sin sonidos. | Business: 4 cuentas y 2 miembros, 37. 8 cuentas y 2 miembros, 65. | Sí, con miembros a 3 cada uno. | Dudoso. El MCP está en beta, solo para algunos clientes. |
| **Later** | TikTok, **solo Shorts**, IG y FB | Sí, según su ayuda | Growth más 1 usuario: unos 54 (41 anual) | Sí, desde Growth | No |
| **Hootsuite** | Las 4 redes | **No.** Pide pasar TikTok a Empresa, y eso quita Creator Rewards. | Unos 297 por 3 usuarios | Sí | Sí, como conector personalizado. Descartado por precio y por TikTok. |
| **Blotato** | Las 4 redes y más, con video largo | Sí y público, según el vendedor | 29 (unos 24 anual) | Sí, con OAuth | Sí, según el vendedor. Conector comunitario, no verificado. |
| **PostFast** | 11 redes, solo Shorts confirmado | Sin datos | Creator: 29 EUR, con 12 cuentas | Sí | Sí, según el vendedor |
| **Upload-Post** | 22 redes. TikTok directo o a borradores. | No dice si sale público | Basic: 24 (16 anual), 5 perfiles | Sí. La clave va como secreto. | Sí, con clave de API y su MCP |
| **Postiz** | Más de 30 redes | No verificado | Nube: 29 a 49. En servidor propio es gratis, pero TikTok sale privado sin auditoría. | No verificado | Sí, como conector personalizado |
| **Zapier, Make o n8n** | Solos no publican en TikTok | No | 0 a 30, más la herramienta de TikTok | Sí | Zapier está en el directorio. Es un paso más y cuesta más. |
| **API oficial propia de YouTube, TikTok o Meta** | Una red cada una | TikTok: sin auditoría solo publica en privado, con cuenta privada y máximo 5 usuarios al día | 0 | Sí, con OAuth | Solo con un servidor propio. YouTube sube en privado hasta pasar la auditoría. TikTok pide apps para el público, no de uso interno. **No conviene.** |

## Datos que valen para todas las opciones
- **Alcance.** Ni TikTok, ni YouTube, ni Meta dicen oficialmente que lo programado llegue a menos gente. Los estudios que dicen que no hay castigo son de los mismos vendedores. Lo que sí baja el alcance es el contenido repetido o con marca de agua de otra app. Hay que subir el archivo limpio de Drive, nunca el que se descarga de TikTok.
- **Creator Rewards.** Pide cuenta **personal** (si se pasa a Empresa, se pierde), 18 años, 10 mil seguidores, 100 mil vistas en 30 días y videos originales de **más de 1 minuto**. Los clips de 30 a 59 segundos no cobran. No hay regla sobre videos subidos por API.
- **México.** Guías de 2026 lo ponen en la lista de Creator Rewards, pero TikTok no publica una lista oficial. No encontré límites por país en los programadores.

## Recomendación para el equipo ahora
1. **Metricool Starter** (unos 20 a 25 USD al mes) para el clip diario en las cuatro redes a las 8 p. m. El dueño de TikTok abre la cuenta de Metricool y conecta su TikTok **personal** con OAuth, con publicación automática activada. También conecta YouTube y la página de Facebook con Instagram. Nadie comparte contraseñas y TikTok sigue en manos de su dueño.
2. **Antes de pagar, una prueba de una semana con el plan gratis** (20 publicaciones). Hay que revisar tres cosas: que el video de TikTok salga **público**, que la cuenta siga como personal y que no se cobre extra por TikTok o YouTube.
3. **Video largo del domingo:** se sigue programando en **YouTube Studio**, porque ahí van los capítulos y las traducciones al inglés y al portugués. El de Facebook va por **Business Suite**. Las dos son gratis y usan roles.
4. **Los otros dos** siguen con sus roles en YouTube Studio y Business Suite. Solo hace falta **Advanced** (53 a 67 USD) si los tres necesitan entrar a Metricool.
5. **Opción de 0 USD:** las herramientas nativas. YouTube Studio, Business Suite y el dueño subiendo TikTok a mano o con TikTok Studio, si le aparece. Es más trabajo diario.
6. **Si Metricool falla con TikTok personal:** Publer Business (37 USD) o Buffer Essentials (24 USD por 4 canales, pero solo Shorts). En los dos hay que probar TikTok personal primero.
7. **Para que cobren:** los clips del jueves y del sábado deben durar más de 1 minuto. Las herramientas que piden pasar TikTok a Empresa se descartan.

## Qué puede automatizar Claude con Metricool
- Programar el clip del día en las cuatro redes a las 8 p. m. Primero hay que terminar de conectar el conector en Claude. Las herramientas son createScheduledPost, getScheduledPosts y updateScheduledPost.
- Escribir el texto y los hashtags de cada red desde el guion de `CLIPS` o `SEMANA`.
- Revisar qué quedó programado y comparar los mejores horarios con getBestTimeToPostByNetwork.
- Marcar las etapas del clip en `/api/estado` después de publicar. Eso ya existe.
- Claude **no** puede poner música de TikTok (para eso, el dueño termina la publicación desde el aviso en su celular) ni pegar las traducciones de YouTube (eso va en Studio).
- Duda: falta confirmar que el conector pueda tomar videos de Google Drive.

## Lo que falta confirmar
1. Si Metricool publica en **público** en TikTok personal y si el plan gratis lo permite. Se resuelve con la prueba.
2. Cuánto cuesta Metricool de verdad: Starter con 5 o 10 marcas, Advanced a 53 o 67 USD, extras por red, y si cobra en pesos.
3. Si a la cuenta personal le aparece el programador de TikTok Studio. El dueño debe revisarlo en la web.
4. Si Creator Rewards está activo en México para esta cuenta. Se ve en TikTok Studio, en Monetización.
5. Si la página de Facebook puede cobrar en México. Se ve en el Panel profesional, en Monetización.
6. Buffer y TikTok personal: sus páginas se contradicen.
7. Cuota de la API de YouTube. Un dato habla de 1,600 unidades por subida (de memoria); otro, de 100 subidas al día. No importa si se usa Studio.
8. Límite de publicaciones por API en Instagram: 50 o 100 en 24 horas.

## Fuentes
- YouTube: https://support.google.com/youtube/answer/1270709 · https://support.google.com/youtube/answer/9481328 · https://developers.google.com/youtube/v3/docs/videos/insert · https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits
- TikTok: https://developers.tiktok.com/doc/content-posting-api-reference-direct-post · https://developers.tiktok.com/doc/content-sharing-guidelines · https://ads.tiktok.com/business/en-US/blog/introducing-video-scheduler-now-you-can-plan-tiktoks-in-advance · https://newsroom.tiktok.com/introducing-the-new-creator-rewards-program
- Meta: https://www.facebook.com/business/help/205614130852988 · https://help.instagram.com/iphone-app/439971288310029 · https://developers.facebook.com/docs/instagram-platform/content-publishing/ · https://developers.facebook.com/docs/video-api/guides/reels-publishing
- Metricool: https://help.metricool.com/en/article/schedule-and-post-on-tiktok-pl1qpr/ · https://help.metricool.com/en/article/schedule-and-publish-on-youtube-btmd1m · https://metricool.com/en/pricing/ · https://metricool.com/premium-vs-free-metricool-plans · https://claude.com/connectors/metricool-social-media-management · https://metricool.com/schedule-tiktok-videos-claude/
- Buffer: https://buffer.com/tiktok · https://support.buffer.com/article/562-using-youtube-shorts-with-buffer · https://buffer.com/faq/plans-pricing/ · https://claude.com/marketplace/connectors/buffer
- Publer: https://publer.com/help/en/article/what-are-publers-plans-and-pricing-15h4yqh/ · https://publer.com/help/en/article/how-to-set-up-and-use-publers-mcp-server-14orlq0/
- Later: https://help.later.com/hc/en-us/articles/360042772934-Enable-Auto-Publishing · https://www.socialpilot.co/insights/later-pricing
- Hootsuite: https://blog.hootsuite.com/tiktok-business-vs-personal · https://www.hootsuite.com/integrations/mcp
- Otras: https://www.blotato.com/pricing.md · https://postfa.st/pricing · https://www.upload-post.com/pricing/ · https://docs.postiz.com/cloud/plans · https://zapier.com/pricing
- Alcance y Creator Rewards (terceros): https://zernio.com/blog/do-scheduled-posts-get-less-reach · https://www.shortsync.app/resources/tiktok-creator-rewards-program-2026 · https://quasa.io/media/tiktok-creator-rewards-program-eligible-countries-in-2026
- Conectores de Claude: https://claude.com/docs/connectors/directory · https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp

No usé información de memoria.
