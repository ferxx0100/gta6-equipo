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

def medir_color(ruta, dur):
    # Muestra un cuadro cada ~2 s y saca percentiles de luz y la saturación media.
    paso = max(dur / 40, 0.5)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", ruta, "-an", "-vf",
                        f"fps=1/{paso:.3f},scale=480:-2,signalstats,metadata=print",
                        "-f", "null", "-"], capture_output=True, text=True)
    def vals(clave):
        return [float(x) for x in re.findall(rf"lavfi\.signalstats\.{clave}=([\d.]+)", r.stderr)]
    ylow, yhigh, yavg, sat = vals("YLOW"), vals("YHIGH"), vals("YAVG"), vals("SATAVG")
    if not ylow:
        return None
    med = lambda xs: sorted(xs)[len(xs) // 2]
    return {"negro": med(ylow), "blanco": med(yhigh), "luz": med(yavg), "sat": med(sat)}


def filtro_color(m):
    """Arma la corrección según la medición. Valores en escala 0-255 (rango de video 16-235)."""
    if not m:
        return "eq=saturation=1.1", {}
    negro = max(0.0, min(m["negro"], 60))
    blanco = min(255.0, max(m["blanco"], 190))
    # Estira niveles: lo que vino como negro pasa a 16, lo que vino como blanco a 235.
    imin = max(0.0, (negro - 16) / 255 * 0.9)
    imax = min(1.0, (blanco + (235 - blanco) * 0.1) / 235)
    niveles = f"colorlevels=rimin={imin:.3f}:gimin={imin:.3f}:bimin={imin:.3f}:rimax={imax:.3f}:gimax={imax:.3f}:bimax={imax:.3f}"
    # Imagen oscura: se levanta un poco el gamma; muy clara: se baja.
    luz = m["luz"]
    gamma = 1.0 + max(-0.12, min(0.18, (110 - luz) / 300))
    # Saturación: si viene lavada se sube más; si ya es fuerte, casi nada.
    sat = 1.0 + max(0.03, min(0.25, (45 - m["sat"]) / 80))
    ajuste = f"eq=gamma={gamma:.3f}:saturation={sat:.3f}:contrast=1.04"
    nitidez = "unsharp=5:5:0.45:3:3:0"
    return ",".join([niveles, ajuste, nitidez]), {"entrada_negro": imin, "entrada_blanco": imax,
                                                    "gamma": gamma, "saturacion": sat}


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

    medida = None if a.sin_color else medir_color(a.entrada, i["dur"])
    fcolor, ajustes = ("null", {}) if a.sin_color else filtro_color(medida)
    rep["color_medido"], rep["color_aplicado"] = medida, ajustes

    if a.solo_analisis:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return

    W, H = (1080, 1920) if a.formato == "vertical" else (1920, 1080)

    # Corte: trim por tramo y concat (video y audio juntos, así no se desfasan).
    partes, n = [], len(conservar)
    for k, (x, y) in enumerate(conservar):
        partes.append(f"[0:v]trim={x}:{y},setpts=PTS-STARTPTS[v{k}]")
        if i["audio"]:
            partes.append(f"[0:a]atrim={x}:{y},asetpts=PTS-STARTPTS[a{k}]")
    if i["audio"]:
        entradas = "".join(f"[v{k}][a{k}]" for k in range(n))
        partes.append(f"{entradas}concat=n={n}:v=1:a=1[vc][ac]")
    else:
        partes.append("".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0[vc]")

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
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-r", "30" if i["fps"] < 45 else "60",
            "-movflags", "+faststart", a.salida]
    correr(cmd)
    rep["salida"] = os.path.basename(a.salida)
    json.dump(rep, open(os.path.splitext(a.salida)[0] + ".json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
