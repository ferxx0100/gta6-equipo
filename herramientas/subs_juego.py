#!/usr/bin/env python3
"""Lee los subtítulos que GTA 6 dibuja en pantalla y los guarda como .srt.

Uso:
  python3 subs_juego.py crudo.mp4 salida.srt

Para qué: los subtítulos del juego salen muy chicos, sobre todo en vertical. Este
script los lee con OCR (Tesseract, en español) y `editar_clip.py --subs salida.srt`
los vuelve a escribir grandes. Es el texto exacto del juego: no hace falta transcribir
ni usar ElevenLabs.

Mejor aún: al grabar, en el juego, Ajustes > IU > Subtítulos: "Todos" y Tamaño
"Grande". Este script es para lo que ya se grabó con letra chica.

Cómo funciona:
1. Recorta la franja de abajo al centro, donde el juego pone los subtítulos.
2. Cinco veces por segundo hace una máscara de las letras (blanco, sin color).
3. Cuando la máscara cambia, empieza otro subtítulo.
4. Lee cada subtítulo con OCR en su cuadro más nítido y quita lo que no parece texto.

Necesita: ffmpeg, numpy y tesseract con el idioma "spa".
"""
import difflib
import re
import unicodedata
import subprocess
import sys

import numpy as np

# Franja de subtítulos en proporción del cuadro (medida en clips de 1920x1080).
X0, X1, Y0, Y1 = 0.20, 0.80, 0.76, 0.95
FPS = 5
ESCALA = 3


def leer_franja(ruta):
    w, h = 1920, 1080
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", ruta],
                         capture_output=True, text=True, check=True).stdout.strip().split("\n")[0]
    w, h = (int(v) for v in out.split(","))
    cx, cy = int(w * X0), int(h * Y0)
    cw, ch = int(w * (X1 - X0)) // 2 * 2, int(h * (Y1 - Y0)) // 2 * 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", ruta, "-vf",
                          f"fps={FPS},crop={cw}:{ch}:{cx}:{cy},format=rgb24",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    n = cw * ch * 3
    cuadros = []
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        cuadros.append(np.frombuffer(b, np.uint8).reshape(ch, cw, 3))
    p.wait()
    return cuadros


def mascara(c):
    """Letras: casi blancas y sin color."""
    c = c.astype(np.int16)
    mn, mx = c.min(axis=2), c.max(axis=2)
    return (mn > 185) & (mx - mn < 40)


def segmentos(mascaras):
    """Tramos donde hay texto y la máscara casi no cambia."""
    segs, ini, ref = [], None, None
    for i, m in enumerate(mascaras):
        hay = m.sum() > 150
        if ini is not None:
            cambia = (not hay) or (np.logical_xor(m, ref).sum() > 0.35 * max(ref.sum(), 1))
            if cambia:
                segs.append((ini, i))
                ini = None
        if ini is None and hay:
            ini, ref = i, m
    if ini is not None:
        segs.append((ini, len(mascaras)))
    return [(a, b) for a, b in segs if b - a >= 2]  # al menos 0.4 s


def ocr(cuadro):
    m = mascara(cuadro)
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return ""
    # Gris invertido (letras oscuras) y todo lo que no está cerca de una letra en blanco.
    cerca = m.copy()
    for d in (1, 2):
        cerca[d:] |= m[:-d]; cerca[:-d] |= m[d:]; cerca[:, d:] |= m[:, :-d]; cerca[:, :-d] |= m[:, d:]
    g = 255 - cuadro.min(axis=2)
    g = np.where(cerca, g, 255).astype(np.uint8)
    g = g[max(0, ys.min() - 8):ys.max() + 9, max(0, xs.min() - 8):xs.max() + 9]
    g = g.repeat(ESCALA, axis=0).repeat(ESCALA, axis=1)
    h, w = g.shape
    pgm = f"P5 {w} {h} 255\n".encode() + g.tobytes()
    txt = subprocess.run(["tesseract", "stdin", "stdout", "-l", "spa", "--psm", "6"],
                         input=pgm, capture_output=True).stdout.decode("utf-8", "ignore")
    return limpiar(txt)


def limpiar(txt):
    lineas = []
    for l in txt.splitlines():
        l = l.strip()
        letras = sum(ch.isalpha() for ch in l)
        if len(l) < 3 or letras < 0.6 * len(l.replace(" ", "")):
            continue  # basura del fondo
        lineas.append(l)
    t = " ".join(lineas)
    t = re.sub(r"\s+", " ", t).strip()
    t = t.replace(" ,", ",").replace(" .", ".").replace("|", "I")
    return t


def _norm(p):
    p = unicodedata.normalize("NFD", p.lower())
    return "".join(c for c in p if c.isalnum())


def quitar_repetido(antes, t):
    """Si t empieza con lo que ya decía el subtítulo anterior (aunque el OCR cambie un
    acento o una letra), deja solo lo nuevo."""
    pa, pt = antes.split(), t.split()
    if len(pt) <= len(pa):
        return t
    a = " ".join(_norm(x) for x in pa)
    b = " ".join(_norm(x) for x in pt[:len(pa)])
    if difflib.SequenceMatcher(None, a, b).ratio() >= 0.85:
        return " ".join(pt[len(pa):])
    return t


def tiempo_srt(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main():
    crudo, salida = sys.argv[1:3]
    cuadros = leer_franja(crudo)
    masc = [mascara(c) for c in cuadros]
    subs = []
    for a, b in segmentos(masc):
        # El cuadro con más letras del tramo suele ser el más nítido (ya terminó el fundido).
        k = max(range(a, b), key=lambda i: masc[i].sum())
        t = ocr(cuadros[k])
        if len(t) < 4:
            continue
        # El juego apila la línea nueva debajo de la anterior: se quita lo ya dicho.
        if subs and a / FPS - subs[-1][1] < 0.5:
            # El juego deja hasta dos líneas anteriores arriba de la nueva.
            recientes = [x[2] for x in subs[-3:] if a / FPS - x[1] < 6]
            for _ in range(3):
                for previo in [" ".join(recientes[-2:])] + recientes[::-1]:
                    t = quitar_repetido(previo, t)
        if subs and subs[-1][2] == t and a / FPS - subs[-1][1] < 0.5:
            subs[-1][1] = b / FPS  # mismo texto partido en dos
            continue
        subs.append([a / FPS, b / FPS, t])
    with open(salida, "w", encoding="utf-8") as f:
        for i, (a, b, t) in enumerate(subs, 1):
            f.write(f"{i}\n{tiempo_srt(a)} --> {tiempo_srt(b)}\n{t}\n\n")
    print(f"{len(subs)} subtítulos en {salida}")


if __name__ == "__main__":
    main()
