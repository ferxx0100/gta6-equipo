"""Cosas que comparten las herramientas del agente de edición."""
import json, os, subprocess, unicodedata, re

BASE = os.environ.get("EDITAR_CLIPS_BASE", os.path.expanduser("~/.cache/editar-clips"))
LETRAS = ["/usr/share/fonts/opentype/inter", os.path.join(BASE, "letras")]


def letra(nombre):
    """Ruta de una letra Inter (por ejemplo 'Inter-Black.otf')."""
    for d in LETRAS:
        p = os.path.join(d, nombre)
        if os.path.exists(p):
            return p
    raise SystemExit(f"Falta la letra {nombre}: corre herramientas/instalar.sh")


def duracion(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", video], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def medidas(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height", "-of", "csv=p=0", video], capture_output=True, text=True, check=True)
    w, h = r.stdout.strip().split(",")[:2]
    return int(w), int(h)


def tiene_audio(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                        "stream=index", "-of", "csv=p=0", video], capture_output=True, text=True)
    return bool(r.stdout.strip())


def leer_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def guardar_json(ruta, datos):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)


def normal(palabra):
    """Palabra sin acentos, signos ni mayúsculas, para comparar."""
    s = unicodedata.normalize("NFD", palabra.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ]", "", s)


def silabas(palabra):
    """Cuenta aproximada de sílabas en español (sirve para repartir el tiempo de una frase)."""
    n = len(re.findall(r"[aeiouáéíóúü]+", palabra.lower()))
    if re.fullmatch(r"\d+", palabra):
        n = max(2, len(palabra) * 2)
    return max(1, n)
