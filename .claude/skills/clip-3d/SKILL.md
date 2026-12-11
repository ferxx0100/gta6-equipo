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
- El kit no está en este repo: el repo es público y el kit es de quien lo compró. En la computadora de quien edita se instala con su instalador. En una sesión en la nube, sigue «En la nube (Linux)».

### En la nube (Linux), probado el 11 de diciembre de 2026
El instalador del kit solo sirve en Mac y Windows, y blender.org está bloqueado en la nube. Funciona así:
1. Pide el zip `kit-diorama-animal.zip` (que lo suba al chat o a su Google Drive) y descomprímelo en una carpeta nueva del scratchpad.
2. `uv venv -p 3.11 venv311` y, con `VIRTUAL_ENV` apuntando ahí, `uv pip install "bpy>=4.2,<5" skia-python numpy opencv-python-headless scipy soundfile uharfbuzz imageio-ffmpeg` (más `faster-whisper` para la voz). `bpy` es Blender como módulo de Python (4.5 LTS).
3. `apt-get install -y libegl1 libegl-mesa0` (Eevee dibuja con la CPU por Mesa; los avisos `EGL_BAD_MATCH` no importan).
4. Crea un `blender` falso que imite `blender -b … -P escena.py -- args`:
   ```bash
   #!/usr/bin/env bash
   args=("$@"); esc=""; rest=()
   for ((i=0;i<${#args[@]};i++)); do
     case "${args[i]}" in -P) esc="${args[i+1]}"; i=$((i+1));; --) rest=("${args[@]:i}"); break;; esac
   done
   exec <venv311>/bin/python -c 'import sys,runpy,bpy; e=sys.argv[1]; sys.argv=[e]+sys.argv[2:]; runpy.run_path(e, run_name="__main__")' "$esc" "${rest[@]}"
   ```
5. Exporta `BLENDER=<ruta del blender falso>` y `KIT_MOTOR=<kit>/diorama-animal/motor`, y usa `PY=<venv311>/bin/python`.
6. Prueba: copia `ejemplos/burro`, corre `capas --escala .5 --samples 6 --frames 30,600` y `prueba 1 20`. A media resolución tarda unos 4 s por cuadro.
7. **Voz sin ElevenLabs (decisión del 11 de diciembre de 2026):** el equipo no usa ElevenLabs gratis porque no permite monetizar. La voz la genera Claude con Kokoro (licencia Apache 2.0, se puede usar en videos monetizados): `uv pip install kokoro-onnx`, `apt-get install -y espeak-ng` y los archivos `kokoro-v1.0.onnx` y `voices-v1.0.bin` de las releases de `thewh1teagle/kokoro-onnx` en GitHub. Voces en español: `em_alex` (la más clara), `em_santa` y `ef_dora`; `lang="es"`. Todo el guion en una sola toma. El `.wav` resultante entra al kit como voz grabada: `PY <kit>/instalar/voz_propia.py <proyecto> <archivo>`.
   Whisper (verificador) baja su modelo de Hugging Face: corre con `HF_HUB_DISABLE_XET=1`. El entorno ya permite `huggingface.co` y sus servidores de descarga.
8. La nube se borra al terminar la sesión: el video final se sube a Google Drive o se manda al chat antes de cerrar.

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

## Escenas y herramientas propias (en este repo)
- `escenas/escena_pareja.py`: escena de personas (Vice City, los Cayos, gimnasio y cárcel) con `persona()`, `vestir()`, `auto()`, `palmera()`, `edificio()`. Cópiala a `<kit>/motor/variantes/burro/` y usa `"escena": "pareja"` en `guion.json`, o cópiala con otro nombre para un tema nuevo.
- `herramientas/voz_kokoro.py <proyecto> <carpeta de modelos>`: lee `lineas.py` del proyecto (lista de `(voz, texto)`) y deja `voz-kokoro.wav` en una sola toma. Kokoro dice «Hasson»: en el audio, «Jason» se manda como «Yéison».
- `herramientas/blender-nube.sh`: el `blender` falso de la nube (necesita `PY`).
- `ejemplos/jason-lucia/`: el primer clip (guion, voces y descripción con fuentes).

## Reglas aprendidas
(Vacío por ahora. Cada corrección del equipo se agrega aquí, con fecha.)
