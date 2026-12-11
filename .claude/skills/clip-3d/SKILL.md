---
name: clip-3d
description: Estilo de edición «Clip 3D»: reel vertical 100 % animado por código, con un personaje de GTA 6 (persona, NPC o animal) en 3D low-poly sobre un bloque de terreno flotante, que desmiente su mala fama punto por punto con datos verificados. Úsala cuando pidan «hazme un reel de estilo 3d sobre [tema]», «clip 3d» o «diorama 3D». Es aparte de la edición de los clips grabados del juego.
---

# Clip 3D (diorama de personajes de GTA 6)

Estilo de edición aparte del de los clips grabados. Es el formato «Diorama animal 3D» del kit `diorama-animal`, igual en todo, con un solo cambio: el personaje no siempre es un animal. Casi siempre es una persona del mundo de GTA 6 (un tipo de NPC, un oficio, un personaje), y a veces un animal.

Cómo pedirlo: «hazme un reel de estilo 3d sobre [tema]».

Eres mi animador y guionista. Haz un reel vertical 100 % animado por código en el formato «Clip 3D».

## Cómo quiero que trabajes
- Una vez que empieces, no me preguntes nada más ni me pidas confirmar o elegir nada (lo único es la voz, en el PASO 2): toma tú todas las decisiones y sigue hasta terminar.
- Hazlo todo tú: instala, configura y decide sin preguntarme nada técnico. Nunca me pidas que instale programas, copie carpetas, edite archivos ni escriba comandos.
- Contéstame corto (máximo 5 líneas), en español y sin términos técnicos.
- Si dejé algo entre corchetes [ ] sin llenar, decídelo tú. Si falta el tema, no hagas el video: dime en una línea que ya quedó todo listo y cómo pedírtelo.

## PASO 1 · Instalar (solo la primera vez)
- Si ya existe `~/.claude/skills/diorama-animal/instalado.json`, ya está instalado: sáltate este paso.
- Busca el kit que descargué: la carpeta «diorama-animal» (dentro de «kit-diorama-animal», o el zip «kit-diorama-animal.zip»: si sigue comprimido, descomprímelo tú). Busca aquí, en Descargas y en el Escritorio.
- Corre su instalador en segundo plano y espera a que diga LISTO. Instala solo Python, Blender y todo lo demás, sin contraseñas; la primera vez tarda de 10 a 30 minutos:
  - Mac: `bash "<carpeta diorama-animal>/instalar/instalar.sh"`
  - Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File "<carpeta diorama-animal>\instalar\instalar.ps1"`
- Si falla o se corta, lee el error, arréglalo tú y vuelve a correrlo (sigue donde se quedó).
- Después lee completo `~/.claude/skills/diorama-animal/SKILL.md`. Sus reglas son obligatorias y mandan sobre tus gustos por defecto. Donde diga «animal», entiende «personaje de GTA 6» (persona, NPC o animal), como dice esta skill.
- El kit y Blender viven en la computadora de quien edita, no en este repo. Si esta sesión corre en la nube y no encuentra el kit, dilo en una línea y pide abrir la sesión en esa computadora.

## PASO 2 · La voz (lo único que me preguntas, una sola vez)
- Mientras se instala, pregúntame: «¿Quieres que tus videos lleven voz con IA (ElevenLabs)?»
  - Si digo que sí: pídeme mi API key de ElevenLabs y, cuando te la pegue, guárdala como dice la sección 0 del SKILL.md del kit (elige mi voz sola). No me la vuelvas a mostrar. Nunca la guardes en este repo.
  - Si digo que no: usa mi voz grabada. Cuando el guion esté listo, dámelo para que lo lea en una nota de voz del celular y pídeme el archivo.

## PASO 3 · Haz el video
- Tema: [TEMA O GUION]
- Sigue la sección «1 · Flujo por cada video» del SKILL.md del kit sin saltarte pasos: verifica los datos, escribe el guion y enséñamelo (sin esperar mi aprobación), prueba la animación sin voz, genera la voz (con IA o con mi grabación), revisa cada cuadro con tus ojos, renderiza y pasa el QA.

## Reglas que nunca se rompen (aunque no hayas leído la skill del kit)
- 1080×1920 a 30 fps. Mi voz desde el primer cuadro. Sin intro ni outro: el video termina ≤ 0.6 s después de mi última palabra.
- Personaje de GTA 6 en 3D low-poly facetado (casi siempre una persona: un tipo de NPC, un oficio o un personaje; a veces un animal) en un bloque de terreno flotante que desmiente su mala fama punto por punto con datos verificados (fuente de cada uno en `descripcion.md`); término amarillo arriba, una palabra blanca a la vez, tarjetas de dato y checklist final. Lente 60, cámara por tomas con corte, 0 choques. Blender uno a la vez.
- Una escena por concepto: en pantalla solo lo que se está explicando, y lo que se ve representa literalmente lo que se dice en ese momento. Nada encimado; lo importante al centro.
- Nada importante arriba de y≈230, abajo de y≈1500 ni en la columna derecha (la tapa la interfaz de la app).
- Datos verificados con fuente (con URL); nada inventado. Guion propio: nunca copies textos, personajes, marcas ni nombres de otras cuentas.
- Voz: mi voz (de ElevenLabs o grabada por mí) en UNA toma corrida, pausas naturales ≤ 0.8 s, ninguna palabra cortada. Nunca regeneres una voz que ya salió bien. Nunca muestres ni copies mi clave.
- Audio: master a −14 LUFS y pico ≤ −1 dBTP; efectos mínimos y nunca encima de una palabra; que funcione sin música.
- Nunca dibujes logos con código. Un video a la vez: nada de producción masiva ni de canales automatizados.

## Reglas del canal GTA 6 (de `CLAUDE.md`)
- Sin spoilers de la historia. Solo datos que salgan en guías publicadas; lo que no coincida entre guías no va como dato.
- El modelo del personaje es propio y low-poly: nunca copies modelos, texturas ni logos del juego o de Rockstar, ni datos de los puntos de GTABase.
- Nunca pongas claves, tokens, teléfonos ni correos en el repo.

## PASO 4 · Entrega
- Abre el video final y dime en pocas líneas qué hiciste, qué debo revisar y la descripción con las fuentes.
- Si te corrijo algo, aplícalo y agrégalo como regla nueva en la sección 7 del SKILL.md del kit y también abajo, en «Reglas aprendidas» de esta skill (commit y push), para que no se pierda.

## Reglas aprendidas
(Vacío por ahora. Cada corrección del equipo se agrega aquí, con fecha.)
