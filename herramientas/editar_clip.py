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

def tramos_silencio(ruta, umbral_db, minimo):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", ruta, "-vn", "-af",
                        f"silencedetect=noise={umbral_db}dB:d={minimo}", "-f", "null", "-"],
                       capture_output=True, text=True)
    ini = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    fin = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(ini, fin + [None] * (len(ini) - len(fin))))


def tramos_quietos(ruta, minimo):
    # Se analiza en baja resolución para que sea rápido.
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", ruta, "-an", "-vf",
                        f"scale=320:-2,freezedetect=n=0.004:d={minimo}", "-f", "null", "-"],
                       capture_output=True, text=True)
    ini = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", r.stderr)]
    fin = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", r.stderr)]
    return list(zip(ini, fin + [None] * (len(ini) - len(fin))))


def unir(tramos):
    tramos = sorted(tramos)
    out = []
    for a, b in tramos:
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def calcular_cortes(ruta, dur, tiene_audio, pausa, margen, umbral_db):
    pausas = []
    if tiene_audio:
        # Silencio largo: el doble del mínimo, para no cortar respiros normales.
        for a, b in tramos_silencio(ruta, umbral_db, pausa * 2):
            pausas.append((a, b if b is not None else dur))
    for a, b in tramos_quietos(ruta, pausa):
        pausas.append((a, b if b is not None else dur))
    # Se deja margen de aire a cada lado de cada pausa.
    quitar = []
    for a, b in unir(pausas):
        a2 = a + margen if a > 0.05 else 0.0
        b2 = b - margen if b < dur - 0.05 else dur
        if b2 - a2 >= 0.3:
            quitar.append([a2, b2])
    conservar, t = [], 0.0
    for a, b in quitar:
        if a > t:
            conservar.append([round(t, 3), round(a, 3)])
        t = b
    if t < dur:
        conservar.append([round(t, 3), round(dur, 3)])
    return conservar, quitar


# ---------- 2. Color ----------

def medir_color(ruta, dur, conservar=None, muestras=48):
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
    return {"negro": float(np.percentile(luz, 0.5)), "blanco": float(np.percentile(luz, 99.7)),
            "luz": float(np.median(luz)), "sat": float(sat.mean()), "cuadros": len(pix)}


def filtro_color(m):
    """Arma la corrección según la medición, sin cambiar el estilo del juego.

    - Niveles: el negro real del clip pasa a negro y el blanco real a blanco.
      Se recorta como máximo el 0.5 % más oscuro y el 0.3 % más claro (nada se quema).
    - Gamma: acerca la luz media a un punto cómodo, solo a medias, para respetar
      atardeceres y noches.
    - Saturación: sube solo si el clip viene lavado.
    """
    if not m:
        return "eq=saturation=1.08", {}
    lo = max(0.0, min(m["negro"] - 2, 40.0))
    hi = min(255.0, max(m["blanco"] + 2, 200.0))
    imin, imax = lo / 255, hi / 255
    niveles = (f"colorlevels=rimin={imin:.4f}:gimin={imin:.4f}:bimin={imin:.4f}"
               f":rimax={imax:.4f}:gimax={imax:.4f}:bimax={imax:.4f}")
    medio = min(max((m["luz"] - lo) / (hi - lo), 0.05), 0.95)
    objetivo = 0.42
    g = math.log(medio) / math.log(objetivo)  # eq: gamma > 1 aclara
    g = 1 + (g - 1) * 0.5
    g = max(0.88, min(1.22, g))
    sat = max(1.0, min(1.22, 1 + (0.36 - m["sat"]) * 1.1))
    ajuste = f"eq=gamma={g:.3f}:saturation={sat:.3f}:contrast=1.03"
    nitidez = "unsharp=5:5:0.40:3:3:0"
    return ",".join([niveles, ajuste, nitidez]), {"negro_a_0": round(lo, 1), "blanco_a_255": round(hi, 1),
                                                    "gamma": round(g, 3), "saturacion": round(sat, 3)}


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


def ass_tiempo(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def escribir_ass(lineas, ancho, alto, ruta):
    vertical = alto > ancho
    tam = int(alto * (0.050 if vertical else 0.075))  # mucho más grande que el del juego
    margen_v = int(alto * (0.24 if vertical else 0.08))  # vertical: debajo del cuadro del juego
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {ancho}
PlayResY: {alto}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Grande,{FUENTE},{tam},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,{max(4, tam // 12)},2,2,60,60,{margen_v},1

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
    p.add_argument("--umbral-db", type=float, default=-38)
    p.add_argument("--sin-cortes", action="store_true")
    p.add_argument("--sin-color", action="store_true")
    p.add_argument("--solo-analisis", action="store_true")
    p.add_argument("--crf", type=int, default=20)
    a = p.parse_args()

    i = info(a.entrada)
    rep = {"entrada": os.path.basename(a.entrada), "duracion_original": round(i["dur"], 2),
           "resolucion": f'{i["w"]}x{i["h"]}', "fps": round(i["fps"], 2)}

    if a.sin_cortes:
        conservar, quitar = [[0.0, i["dur"]]], []
    else:
        conservar, quitar = calcular_cortes(a.entrada, i["dur"], i["audio"], a.pausa, a.margen, a.umbral_db)
    rep["cortes"] = quitar
    rep["segundos_quitados"] = round(sum(b - x for x, b in quitar), 2)
    rep["duracion_final"] = round(sum(b - x for x, b in conservar), 2)

    medida = None if a.sin_color else medir_color(a.entrada, i["dur"], conservar)
    fcolor, ajustes = ("null", {}) if a.sin_color else filtro_color(medida)
    rep["color_medido"], rep["color_aplicado"] = medida, ajustes

    if a.solo_analisis:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return

    W, H = (1080, 1920) if a.formato == "vertical" else (1920, 1080)

    # Corte en una sola pasada: se dejan solo los cuadros y muestras de los tramos que
    # se conservan y se renumeran los tiempos. Usa poca memoria (no guarda cuadros).
    fps_out = 60 if i["fps"] >= 45 else 30
    cond = "+".join(f"between(t,{x},{y})" for x, y in conservar)
    partes = [f"[0:v]fps={fps_out},select='{cond}',setpts=N/({fps_out}*TB)[vc]"]
    if i["audio"]:
        partes.append(f"[0:a]aselect='{cond}',asetpts=N/SR/TB[ac]")

    partes.append(f"[vc]{fcolor},format=yuv420p[vg]")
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
        for texto, x, y in frases(leer_palabras(a.subs)):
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
        partes.append("[ac]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[ao]")

    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.entrada,
           "-filter_complex", ";".join(partes), "-map", f"[{ultimo}]"]
    if i["audio"]:
        cmd += ["-map", "[ao]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-r", str(fps_out),
            "-movflags", "+faststart", a.salida]
    correr(cmd)
    rep["salida"] = os.path.basename(a.salida)
    json.dump(rep, open(os.path.splitext(a.salida)[0] + ".json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
