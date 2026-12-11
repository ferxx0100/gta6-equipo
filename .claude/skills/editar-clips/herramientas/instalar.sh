#!/usr/bin/env bash
# Prepara la nube para el agente de edición. Se puede correr varias veces.
# Deja todo en ~/.cache/editar-clips (venv, modelos de Kokoro y letras).
set -euo pipefail
BASE="${EDITAR_CLIPS_BASE:-$HOME/.cache/editar-clips}"
mkdir -p "$BASE/modelos"
export HF_HUB_DISABLE_XET=1

# 1. Programas del sistema (ffmpeg ya viene en la imagen; espeak-ng lo pide Kokoro).
if ! command -v espeak-ng >/dev/null 2>&1; then
  (apt-get install -y espeak-ng >/dev/null 2>&1) || (apt-get update -qq >/dev/null && apt-get install -y espeak-ng >/dev/null)
fi
command -v ffmpeg >/dev/null || { apt-get update -qq >/dev/null; apt-get install -y ffmpeg >/dev/null; }

# 2. Python con Kokoro (voz, licencia Apache 2.0) y faster-whisper (tiempos de cada palabra).
if [ ! -x "$BASE/venv/bin/python" ]; then
  uv venv -q -p 3.11 "$BASE/venv" 2>/dev/null || uv venv -q "$BASE/venv"
fi
VIRTUAL_ENV="$BASE/venv" uv pip install -q kokoro-onnx soundfile numpy pillow faster-whisper

# 3. Modelos de Kokoro (releases públicas de thewh1teagle/kokoro-onnx en GitHub).
R=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s "$BASE/modelos/$f" ] || curl -sSL --retry 3 -o "$BASE/modelos/$f" "$R/$f"
done

# 4. Letras: Inter (licencia OFL). Si la imagen no la trae, se baja de su release en GitHub.
if ! ls /usr/share/fonts/opentype/inter/Inter-Black.otf >/dev/null 2>&1 && [ ! -s "$BASE/letras/Inter-Black.otf" ]; then
  mkdir -p "$BASE/letras"
  curl -sSL --retry 3 -o /tmp/inter.zip https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip
  python3 -c "import zipfile,sys; z=zipfile.ZipFile('/tmp/inter.zip'); [open(sys.argv[1]+'/'+n.split('/')[-1],'wb').write(z.read(n)) for n in z.namelist() if n.endswith(('Inter-Black.otf','Inter-Bold.otf','Inter-Medium.otf','Inter-Regular.otf','Inter-SemiBold.otf','InterDisplay-Black.otf'))]" "$BASE/letras"
fi

echo "LISTO $BASE"
