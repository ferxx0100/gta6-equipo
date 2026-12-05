#!/usr/bin/env python3
"""Edita un clip crudo de GTA 6: quita pausas, corrige color y pone subtítulos grandes.

Uso:
  python3 editar_clip.py ENTRADA.mp4 SALIDA.mp4 [--subs palabras.json|subs.srt]
         [--formato vertical|horizontal] [--pausa 0.8] [--margen 0.15]
         [--sin-cortes] [--sin-color] [--solo-analisis]

Qué hace, en orden:
  1. Pausas: busca tramos con silencio (audio) y tramos donde la imagen no se mueve
     (menús, pantalla quieta). Corta los que duran más de --pausa segundos y deja
     --margen segundos de aire a cada lado para que no se oiga brusco.
  2. Color: mide los niveles reales del clip (negros, blancos y saturación) y los
     estira para que el negro sea negro y el blanco no se queme. Suma un poco de
     saturación y nitidez. Sin LUT fija: cada clip se corrige según cómo viene.
  3. Subtítulos: toma la transcripción (JSON de palabras de ElevenLabs o un SRT),
     la ajusta a los cortes y la quema grande, en frases cortas, con contorno negro.
  4. Formato: vertical 1080x1920 (el juego al centro y el mismo cuadro desenfocado
     de fondo) o horizontal 1920x1080.
  Audio: normalizado a -14 LUFS (lo que piden YouTube y TikTok).

Se guarda al lado de SALIDA un .json con todo lo que se hizo (cortes, color, tiempos).
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys

FUENTE = "Inter ExtraBold"


def correr(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"Falló: {' '.join(cmd[:6])}...")
    return r


def info(ruta):
    r = correr(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", ruta])
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    num, den = v.get("avg_frame_rate", "30/1").split("/")
    return {
        "dur": float(d["format"]["duration"]),
        "w": int(v["width"]), "h": int(v["height"]),
        "fps": float(num) / float(den or 1),
        "audio": a is not None,
    }


# ---------- 1. Pausas ----------

PASO = 0.1  # el análisis va en ventanas de 0.1 s


def medir_movimiento(ruta):
    """Por ventana: cuánto cambia la imagen y su luz media (0-255, 160x90 en gris)."""
    import numpy as np
    W, H = 160, 90
    v = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", ruta, "-an", "-vf",
                        f"fps={1 / PASO:g},scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                       capture_output=True).stdout
    f = np.frombuffer(v, np.uint8).reshape(-1, H, W).astype(np.float32)
    return np.r_[0.0, np.abs(np.diff(f, axis=0)).mean((1, 2))], f.mean((1, 2))


def medir_audio(ruta, filtro):
    """Volumen en dB de cada ventana, con un filtro de ffmpeg antes (por ejemplo, banda de voz)."""
    import numpy as np
    a = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", ruta, "-vn", "-ac", "1",
                        "-ar", "16000", "-af", filtro, "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(a, np.int16).astype(np.float32) / 32768
    n = int(16000 * PASO)
    k = len(x) // n
    x = x[:k * n].reshape(k, n)
    return 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-6)


def tramos(mascara):
    """[(inicio, fin)] en ventanas, de cada racha de True."""
    out, ini = [], None
    for k, m in enumerate(list(mascara) + [False]):
        if m and ini is None:
            ini = k
        elif not m and ini is not None:
            out.append((ini, k))
            ini = None
    return out


def calcular_cortes(ruta, dur, tiene_audio, pausa, margen, umbral_db, umbral_mov=0.65,
                    palabras=None):
    """Decide qué tramos quitar.

    Un tramo es "muerto" si la imagen casi no se mueve (personaje parado, menú, mapa)
    o si hay silencio, y además nadie habla. La voz se detecta por la banda de voz
    (300-3400 Hz) cuando sube 7 dB sobre el ambiente del clip, y por la transcripción
    si la hay. Así nunca se corta a media frase aunque la cámara esté quieta.
    """
    import numpy as np
    mov, luz = medir_movimiento(ruta)
    n = len(mov)
    if tiene_audio:
        full = medir_audio(ruta, "anull")
        voz_db = medir_audio(ruta, "highpass=f=300,lowpass=f=3400")
        n = min(n, len(full), len(voz_db))
        full, voz_db = full[:n], voz_db[:n]
    mov, luz = mov[:n], luz[:n]
    # Movimiento suavizado con mediana de 1 s, para que un brinco suelto no cuente.
    suave = np.array([np.median(mov[max(0, k - 5):k + 5]) for k in range(n)])
    quieto = suave < umbral_mov
    if tiene_audio:
        silencio = full < umbral_db
        mudo = full < -60  # silencio digital (menú de pausa, carga): nunca tiene voz
    else:
        silencio = mudo = np.zeros(n, bool)
    if palabras is not None:
        # Con transcripción, la voz es exactamente donde hay palabras. Así el ruido
        # de fondo (fuego, motor, lluvia) no se confunde con voz.
        voz = np.zeros(n, bool)
        for p in palabras:
            voz[max(0, int((p[1] - 0.25) / PASO)):int((p[2] + 0.25) / PASO) + 1] = True
    elif tiene_audio:
        prom = np.convolve(voz_db, np.ones(3) / 3, mode="same")
        voz = prom > np.percentile(voz_db, 20) + 7
    else:
        voz = np.zeros(n, bool)
    # La voz protege medio segundo antes y después.
    proteg = (np.convolve(voz.astype(float), np.ones(11), mode="same") > 0) & ~mudo
    muerto = ((quieto | silencio) & ~proteg) | mudo
    brinco = max(8.0, 5 * float(np.median(mov)))

    quitar = []
    for a, b in tramos(muerto):
        if (b - a) * PASO < pausa and not mudo[a:b].all():
            continue
        ma, mb = margen, margen
        # Si justo antes hay un cambio brusco de imagen (se abre el mapa o un menú),
        # el corte empieza ahí, para que no quede un destello.
        ventana = mov[max(1, a - 15):a + 1]
        if len(ventana) and ventana.max() > brinco:
            a = max(1, a - 15) + int(ventana.argmax())
            ma = 0.0
        # Igual al final: si se cierra un menú justo después, el corte llega hasta ahí.
        ventana = mov[b:min(n, b + 4)]
        if len(ventana) and ventana.max() > brinco:
            b = b + int(ventana.argmax())
            mb = 0.0
        # Fundidos a negro: si la imagen se oscurece justo antes o se aclara justo
        # después, el corte se extiende hasta que la luz regresa a lo normal (máx. 2 s).
        ref = luz[max(0, a - 25):max(1, a - 20)].mean() if a > 20 else luz[a]
        k = a
        while k > max(0, a - 20) and luz[k - 1] < 0.6 * ref:
            k -= 1
        if k < a:
            a, ma = k, 0.0
        ref = luz[min(n - 1, b + 20):min(n, b + 25)].mean() if b + 20 < n else luz[min(b, n - 1)]
        k = b
        while k < min(n - 1, b + 20) and luz[k] < 0.6 * ref:
            k += 1
        if k > b:
            b, mb = k, 0.0
        t0 = a * PASO + ma if a > 0 else 0.0
        t1 = b * PASO - mb if b < n else dur
        if t1 - t0 >= 0.3:
            quitar.append([round(t0, 3), round(t1, 3)])
    # Si entre dos cortes queda un pedazo sin voz que es corto (menos de 2 s) o casi
    # quieto, se ve como tirón: se unen en un solo corte.
    unidos = []
    for a, b in quitar:
        if unidos:
            pa, pb = unidos[-1]
            k0, k1 = int(pb / PASO), int(a / PASO) + 1
            casi_quieto = float(np.mean(suave[k0:k1])) < 1.5 * umbral_mov if k1 > k0 else True
            if not proteg[k0:k1].any() and (a - pb < 2.0 or casi_quieto):
                unidos[-1][1] = max(pb, b)
                continue
        unidos.append([a, b])
    quitar = unidos
    conservar, t = [], 0.0
    for a, b in quitar:
        if a > t:
            conservar.append([round(t, 3), round(a, 3)])
        t = max(t, b)
    if t < dur:
        conservar.append([round(t, 3), round(dur, 3)])
    conservar = [c for c in conservar if c[1] - c[0] >= 0.4 or c[0] == 0.0]
    # Los cortes caen en la rejilla de cuadros de 60 fps, para que audio y video corten igual.
    rej = lambda t: round(round(t * 60) / 60, 4)
    conservar = [[rej(a), rej(b)] for a, b in conservar]
    quitar = [[conservar[k][1], conservar[k + 1][0]] for k in range(len(conservar) - 1)]
    if conservar and conservar[0][0] > 0:
        quitar.insert(0, [0.0, conservar[0][0]])
    if conservar and conservar[-1][1] < rej(dur):
        quitar.append([conservar[-1][1], rej(dur)])
    return conservar, quitar


# ---------- 2. Color ----------

def medir_color(ruta, dur, conservar=None, muestras=96):
    """Toma ~48 cuadros repartidos (solo de lo que se queda) y mide el histograma real.

    Devuelve, en escala 0-255 (RGB completo): negro (percentil 0.5 de luz), blanco
    (percentil 99.7), luz media (mediana) y saturación media (0 a 1).
    """
    import numpy as np
    tramos = conservar or [[0.0, dur]]
    total = sum(b - a for a, b in tramos)
    tiempos = []
    for k in range(muestras):
        t = total * (k + 0.5) / muestras
        for a, b in tramos:
            if t <= b - a:
                tiempos.append(a + t)
                break
            t -= b - a
    W, H = 320, 180
    pix = []
    for t in tiempos:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", ruta,
                            "-frames:v", "1", "-vf", f"scale={W}:{H}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                           capture_output=True)
        if len(r.stdout) == W * H * 3:
            pix.append(np.frombuffer(r.stdout, np.uint8).reshape(-1, 3))
    if not pix:
        return None
    px = np.concatenate(pix).astype(np.float32)
    luz = px @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mx, mn = px.max(1), px.min(1)
    sat = np.where(mx > 8, (mx - mn) / np.maximum(mx, 1), 0)
    global _CUADROS
    _CUADROS = pix  # se guardan para simular la corrección en filtro_color
    return {"negro": float(np.percentile(luz, 0.5)), "blanco": float(np.percentile(luz, 99.7)),
            "luz": float(np.median(luz)), "sat": float(sat.mean()), "cuadros": len(pix)}


_CUADROS = []


def simular(px, lo, hi, g, sat, con):
    """Aproxima colorlevels + eq de ffmpeg sobre píxeles RGB (0-255). Devuelve RGB."""
    import numpy as np
    x = np.clip((px - lo) / (hi - lo), 0, 1)
    y = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    c = x - y[:, None]  # color sin la luz
    y2 = np.clip((y - 0.5) * con + 0.5, 0, 1) ** (1 / g)
    return (y2[:, None] + c * sat) * 255


def quemado_extra(cuadros, lo, hi, g, sat, con):
    """El peor cuadro: % de píxeles que se queman de más por la corrección."""
    import numpy as np
    if not cuadros:
        return 0.0
    extra = []
    for f in cuadros:
        f = f.astype(np.float32)
        antes = (f >= 254).any(1).mean()
        despues = (simular(f, lo, hi, g, sat, con) >= 254).any(1).mean()
        extra.append(100 * max(0.0, despues - antes))
    return float(max(extra))


# Looks que se aplican después de la corrección medida. Se comparan en
# docs/edicion-automatica.md; "vivo" quedó aprobado el 5 de diciembre de 2026.
_S_SUAVE = "curves=all='0/0 0.12/0.09 0.5/0.5 0.88/0.91 1/1'"
_S_FUERTE = "curves=all='0/0 0.10/0.06 0.30/0.26 0.5/0.5 0.75/0.79 0.92/0.95 1/1'"
LOOKS = {
    "natural": "unsharp=5:5:0.40:3:3:0",
    "vivo": f"{_S_SUAVE},vibrance=intensity=0.25,cas=strength=0.5",
    "cine": (f"{_S_FUERTE},colorbalance=rs=-0.06:bs=0.08:rh=0.06:gh=0.02:bh=-0.05:pl=1,"
             "vibrance=intensity=0.15,cas=strength=0.5"),
    "punch": f"{_S_FUERTE},vibrance=intensity=0.40,colortemperature=temperature=6000:mix=0.3,cas=strength=0.7",
}
LOOK_DEFECTO = "vivo"


def filtro_color(m, look=LOOK_DEFECTO):
    """Arma la corrección según la medición, sin cambiar el estilo del juego.

    - Niveles: el negro real del clip pasa a negro y el blanco real a blanco.
      Se recorta como máximo el 0.5 % más oscuro y el 0.3 % más claro (nada se quema).
    - Gamma: acerca la luz media a un punto cómodo, solo a medias, para respetar
      atardeceres y noches.
    - Saturación: sube solo si el clip viene lavado.
    """
    if not m:
        return f"eq=saturation=1.08,{LOOKS[look]}", {"look": look}
    lo = max(0.0, min(m["negro"] - 2, 40.0))
    # El blanco solo se estira si viene apagado (el juego casi siempre llega a ~240-255).
    hi = 255.0 if m["blanco"] >= 225 else max(m["blanco"] + 8, 200.0)
    imin, imax = lo / 255, hi / 255
    niveles = (f"colorlevels=rimin={imin:.4f}:gimin={imin:.4f}:bimin={imin:.4f}"
               f":rimax={imax:.4f}:gimax={imax:.4f}:bimax={imax:.4f}")
    medio = min(max((m["luz"] - lo) / (hi - lo), 0.05), 0.95)
    objetivo = 0.42
    g = math.log(medio) / math.log(objetivo)  # eq: gamma > 1 aclara
    g = 1 + (g - 1) * 0.5
    g = max(0.88, min(1.22, g))
    sat = max(1.0, min(1.22, 1 + (0.36 - m["sat"]) * 1.1))
    # Protección de altas luces: se simula la corrección en los cuadros medidos y se
    # suaviza (primero gamma, luego saturación) hasta que ningún cuadro queme más
    # del 1 % de la imagen además de lo que ya venía quemado.
    for _ in range(30):
        if quemado_extra(_CUADROS, lo, hi, g, sat, 1.0) <= 1.0:
            break
        if g > 1.0:
            g = max(1.0, g - 0.02)
        elif sat > 1.0:
            sat = max(1.0, sat - 0.02)
        else:
            hi = min(255.0, hi + 2)
            imax = hi / 255
            niveles = (f"colorlevels=rimin={imin:.4f}:gimin={imin:.4f}:bimin={imin:.4f}"
                       f":rimax={imax:.4f}:gimax={imax:.4f}:bimax={imax:.4f}")
    ajuste = f"eq=gamma={g:.3f}:saturation={sat:.3f}"
    return ",".join([niveles, ajuste, LOOKS[look]]), {"negro_a_0": round(lo, 1), "blanco_a_255": round(hi, 1),
                                                        "gamma": round(g, 3), "saturacion": round(sat, 3),
                                                        "look": look}


# ---------- 3. Subtítulos ----------

def leer_palabras(ruta):
    """Devuelve [(texto, inicio, fin)] desde un JSON de palabras o un SRT."""
    if ruta.endswith(".srt"):
        bloques = open(ruta, encoding="utf-8").read().strip().split("\n\n")
        out = []
        for b in bloques:
            ls = b.strip().splitlines()
            tl = next((l for l in ls if "-->" in l), None)
            if not tl:
                continue
            def s(t):
                h, mi, rest = t.strip().replace(",", ".").split(":")
                return int(h) * 3600 + int(mi) * 60 + float(rest)
            a, b2 = [s(x) for x in tl.split("-->")]
            texto = " ".join(ls[ls.index(tl) + 1:])
            pals = texto.split()
            for i, p in enumerate(pals):  # reparte el tiempo entre las palabras
                out.append((p, a + (b2 - a) * i / len(pals), a + (b2 - a) * (i + 1) / len(pals)))
        return out
    d = json.load(open(ruta, encoding="utf-8"))
    if isinstance(d, dict) and "transcripts" in d:  # respuesta completa de ElevenLabs
        d = d["transcripts"][0]
    idioma = d.get("language_code", "spa") if isinstance(d, dict) else "spa"
    if not str(idioma).startswith(("spa", "es")) and not os.environ.get("SUBS_CUALQUIER_IDIOMA"):
        # En el canal todo el diálogo es en español. Otro idioma casi siempre es la
        # radio o música del juego: no se subtitula y se avisa.
        sys.stderr.write(f"AVISO: la transcripción viene en '{idioma}', no en español. "
                         "Puede ser música del juego (la regla es dejarla en cero). "
                         "No se ponen subtítulos.\n")
        return []
    pals = d.get("words", d) if isinstance(d, dict) else d
    out = []
    for w in pals:
        if w.get("type", "word") != "word":
            continue
        t = (w.get("text") or w.get("word") or "").strip()
        if t:
            out.append((t, float(w["start"]), float(w["end"])))
    return out


def mover_tiempo(t, conservar):
    """Pasa un tiempo del clip crudo al clip ya cortado. None si cae en un corte."""
    acumulado = 0.0
    for a, b in conservar:
        if a <= t <= b:
            return acumulado + (t - a)
        acumulado += b - a
    return None


def frases(palabras, max_pal=5, max_seg=2.4, max_chars=26):
    grupos, g = [], []
    for p in palabras:
        if g and (len(g) >= max_pal or p[2] - g[0][1] > max_seg
                  or len(" ".join(x[0] for x in g + [p])) > max_chars
                  or p[1] - g[-1][2] > 0.6):
            grupos.append(g)
            g = []
        g.append(p)
        if p[0][-1:] in ".?!":
            grupos.append(g)
            g = []
    if g:
        grupos.append(g)
    return [(" ".join(x[0] for x in g), g[0][1], g[-1][2]) for g in grupos]


def frases_juego(palabras, max_chars=54):
    """Para subtítulos que ya vienen en frases (un .srt): cada subtítulo del juego sale
    completo si cabe en tres renglones. Si no, se parte por oraciones, y una oración que
    no cabe se parte en pedazos parejos, nunca a media palabra."""
    bloques, g = [], []
    for p in palabras:
        if g and p[1] - g[-1][2] > 0.05:  # empieza otro subtítulo del .srt
            bloques.append(g); g = []
        g.append(p)
    if g:
        bloques.append(g)

    def largo(ws):
        return len(" ".join(x[0] for x in ws))

    def parejo(ws):
        k = math.ceil(largo(ws) / max_chars)
        meta, out, trozo = largo(ws) / k, [], []
        for p in ws:
            if trozo and largo(trozo + [p]) > meta + 6 and len(out) < k - 1:
                out.append(trozo); trozo = []
            trozo.append(p)
        return out + [trozo]

    out = []
    for bl in bloques:
        if largo(bl) <= max_chars:
            out.append(bl); continue
        oraciones, o = [], []
        for p in bl:
            o.append(p)
            if p[0][-1:] in ".?!":
                oraciones.append(o); o = []
        if o:
            oraciones.append(o)
        actual = []
        for o in oraciones:
            if actual and largo(actual + o) > max_chars:
                out.append(actual); actual = []
            if largo(o) > max_chars:
                if actual:
                    out.append(actual); actual = []
                out.extend(parejo(o))
            else:
                actual += o
        if actual:
            out.append(actual)
    return [(" ".join(x[0] for x in g), g[0][1], g[-1][2]) for g in out]


def ass_tiempo(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def escribir_ass(lineas, ancho, alto, ruta):
    vertical = alto > ancho
    tam = int(alto * (0.045 if vertical else 0.065))  # mucho más grande que el del juego
    margen_v = int(alto * (0.24 if vertical else 0.08))  # vertical: debajo del cuadro del juego
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {ancho}
PlayResY: {alto}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Grande,Inter Black,{tam},&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,{max(5, tam // 11)},4,2,50,50,{margen_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(cab)
        for texto, a, b in lineas:
            texto = texto.upper().replace("{", "(").replace("}", ")")
            f.write(f"Dialogue: 0,{ass_tiempo(a)},{ass_tiempo(max(b, a + 0.5))},Grande,,0,0,0,,{texto}\n")


# ---------- Armado ----------

def main():
    p = argparse.ArgumentParser()
    p.add_argument("entrada")
    p.add_argument("salida")
    p.add_argument("--subs")
    p.add_argument("--formato", choices=["vertical", "horizontal"], default="vertical")
    p.add_argument("--pausa", type=float, default=0.8)
    p.add_argument("--margen", type=float, default=0.15)
    p.add_argument("--umbral-db", type=float, default=-45)
    p.add_argument("--umbral-mov", type=float, default=0.65)
    p.add_argument("--sin-cortes", action="store_true")
    p.add_argument("--sin-color", action="store_true")
    p.add_argument("--solo-analisis", action="store_true")
    p.add_argument("--crf", type=int, default=20)
    p.add_argument("--look", choices=sorted(LOOKS), default=LOOK_DEFECTO)
    a = p.parse_args()

    i = info(a.entrada)
    rep = {"entrada": os.path.basename(a.entrada), "duracion_original": round(i["dur"], 2),
           "resolucion": f'{i["w"]}x{i["h"]}', "fps": round(i["fps"], 2)}

    palabras = leer_palabras(a.subs) if a.subs else None
    if a.sin_cortes:
        conservar, quitar = [[0.0, i["dur"]]], []
    else:
        conservar, quitar = calcular_cortes(a.entrada, i["dur"], i["audio"], a.pausa, a.margen,
                                            a.umbral_db, a.umbral_mov, palabras)
    rep["cortes"] = quitar
    rep["segundos_quitados"] = round(sum(b - x for x, b in quitar), 2)
    rep["duracion_final"] = round(sum(b - x for x, b in conservar), 2)

    medida = None if a.sin_color else medir_color(a.entrada, i["dur"], conservar)
    fcolor, ajustes = ("null", {}) if a.sin_color else filtro_color(medida, a.look)
    rep["color_medido"], rep["color_aplicado"] = medida, ajustes

    if a.solo_analisis:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return

    W, H = (1080, 1920) if a.formato == "vertical" else (1920, 1080)

    # Corte en una sola pasada: se dejan solo los cuadros y muestras de los tramos que
    # se conservan y se renumeran los tiempos. Usa poca memoria (no guarda cuadros).
    fps_out = 60 if i["fps"] >= 45 else 30
    # Video: select por cuadro (los cortes ya caen en la rejilla de 60 fps).
    # Audio: atrim por tramo y concat, exacto a la muestra, para que no se adelante.
    cond = "+".join(f"gte(t,{x - 0.001:.4f})*lt(t,{y - 0.001:.4f})" for x, y in conservar)
    partes = [f"[0:v]fps={fps_out},select='{cond}',setpts=N/({fps_out}*TB)[vc]"]
    cadena_audio = []
    if i["audio"]:
        for k, (x, y) in enumerate(conservar):
            cadena_audio.append(f"[0:a]atrim={x}:{y},asetpts=PTS-STARTPTS[a{k}]")
        cadena_audio.append("".join(f"[a{k}]" for k in range(len(conservar)))
                            + f"concat=n={len(conservar)}:v=0:a=1[ac]")
        partes += cadena_audio

    partes.append(f"[vc]{fcolor},format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv[vg]")
    if a.formato == "vertical":
        partes.append("[vg]split[fa][fb]")
        partes.append(f"[fa]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.08[fondo]")
        partes.append(f"[fb]scale={W}:-2[frente]")
        partes.append("[fondo][frente]overlay=(W-w)/2:(H-h)/2[vf]")
    else:
        partes.append(f"[vg]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2[vf]")

    ultimo = "vf"
    if a.subs:
        lineas = []
        # Un .srt (por ejemplo, los subtítulos del juego leídos con subs_juego.py) ya viene
        # en frases: se muestran casi completas, como en el juego. Las palabras sueltas de
        # una transcripción se agrupan en pedazos cortos.
        armar = frases_juego if a.subs.endswith(".srt") else frases
        for texto, x, y in armar(leer_palabras(a.subs)):
            x2, y2 = mover_tiempo(x, conservar), mover_tiempo(y, conservar)
            if x2 is None and y2 is None:
                continue
            x2 = x2 if x2 is not None else (y2 - (y - x))
            y2 = y2 if y2 is not None else (x2 + (y - x))
            lineas.append((texto, max(0, x2), y2))
        ass = os.path.splitext(a.salida)[0] + ".ass"
        escribir_ass(lineas, W, H, ass)
        partes.append(f"[vf]ass='{ass}'[vs]")
        ultimo = "vs"
        rep["subtitulos"] = len(lineas)

    if i["audio"]:
        # Volumen en dos pasadas: primero se mide y luego se aplica una ganancia fija,
        # así se respeta la diferencia entre ambiente y voces y se llega a -14 LUFS.
        med = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.entrada, "-filter_complex",
                              ";".join(cadena_audio) + ";[ac]loudnorm=I=-14:TP=-1.5:LRA=20:print_format=json[m]",
                              "-map", "[m]", "-f", "null", "-"], capture_output=True, text=True).stderr
        m = json.loads(med[med.rfind("{"):med.rfind("}") + 1])
        # Ganancia fija (no cambia la mezcla entre ambiente y voces) y un limitador
        # que deja los picos en -3 dB, con margen para lo que suba al codificar en AAC.
        ganancia = -14.0 - float(m["input_i"])
        limitar = "aresample=192000,alimiter=limit=0.708:attack=1:release=60:level=false,aresample=48000"
        # El limitador baja un poco el volumen total; se mide otra vez y se compensa
        # (hasta 2 dB) para quedar en -14 LUFS.
        med2 = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.entrada, "-filter_complex",
                               ";".join(cadena_audio) + f";[ac]volume={ganancia:.2f}dB,{limitar},"
                               "loudnorm=I=-14:TP=-1.5:LRA=20:print_format=json[m]",
                               "-map", "[m]", "-f", "null", "-"], capture_output=True, text=True).stderr
        m2 = json.loads(med2[med2.rfind("{"):med2.rfind("}") + 1])
        ganancia += max(0.0, min(2.0, -14.0 - float(m2["input_i"])))
        partes.append(f"[ac]volume={ganancia:.2f}dB,{limitar}[ao]")
        rep["ganancia_db"] = round(ganancia, 2)
        rep["volumen_medido_lufs"] = float(m["input_i"])

    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.entrada,
           "-filter_complex", ";".join(partes), "-map", f"[{ultimo}]"]
    if i["audio"]:
        cmd += ["-map", "[ao]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-r", str(fps_out),
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-movflags", "+faststart", a.salida]
    correr(cmd)
    rep["salida"] = os.path.basename(a.salida)
    json.dump(rep, open(os.path.splitext(a.salida)[0] + ".json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
