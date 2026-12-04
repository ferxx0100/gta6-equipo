#!/usr/bin/env python3
"""Arma un corto vertical de solo texto a partir de una ficha JSON.

Uso:
  python3 armar_corto.py ficha.json crudo.mp4 salida.mp4

La ficha dice qué tramos del crudo usar y qué texto va en cada uno:
  {
    "titulo": "El gym te da un tatuaje",
    "tramos": [
      {"desde": 146.0, "hasta": 148.9, "texto": "EL GYM DE GTA 6\\nTE DA UN TATUAJE"},
      {"desde": 30.0,  "hasta": 35.0,  "texto": "PRESS DE BANCA · 10"}
    ],
    "audio": "sin"            # "sin" (por defecto) o "juego"
  }

Reglas del canal que aplica (ver CONTEXTO.md y la guía de estrategia):
- Corto de solo texto: 10 a 30 s, con texto propio en español (en los cortos sí va
  texto quemado; en los clips con voz, no).
- Sin audio del juego por defecto: la radio o la música del juego traen reclamos de
  Content ID. Quien publica puede poner un sonido de la biblioteca de cada red.
- Mismo color que editar_clip.py (medido en los tramos que se usan) y formato
  vertical 1080x1920 con el cuadro del juego al centro y fondo desenfocado.
- Texto grande, sans serif, en mayúsculas, arriba del cuadro del juego.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import editar_clip as e  # noqa: E402

W, H = 1080, 1920


def ass(tramos, ruta):
    tam = 86
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Texto,{e.FUENTE},{tam},&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,1,0,1,6,3,8,70,70,330,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    t = 0.0
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(cab)
        for tr in tramos:
            d = tr["hasta"] - tr["desde"]
            texto = tr.get("texto", "").upper().replace("\n", "\\N").replace("{", "(").replace("}", ")")
            if texto:
                f.write(f"Dialogue: 0,{e.ass_tiempo(t)},{e.ass_tiempo(t + d)},Texto,,0,0,0,,{texto}\n")
            t += d
    return t


def main():
    ficha_ruta, crudo, salida = sys.argv[1:4]
    ficha = json.load(open(ficha_ruta, encoding="utf-8"))
    tramos = ficha["tramos"]
    con_audio = ficha.get("audio", "sin") == "juego"
    info = e.info(crudo)
    fps = 60 if info["fps"] >= 45 else 30
    for tr in tramos:
        if tr["hasta"] > info["dur"] - 0.05:
            sys.stderr.write(f"AVISO: el tramo {tr['desde']}-{tr['hasta']} pasa del final del crudo "
                             f"({info['dur']:.2f} s); se recorta.\n")
            tr["hasta"] = round(info["dur"] - 0.05, 3)
        if tr["hasta"] - tr["desde"] < 0.5:
            sys.exit(f"El tramo {tr['desde']}-{tr['hasta']} dura menos de 0.5 s.")

    conservar = [[tr["desde"], tr["hasta"]] for tr in tramos]
    medida = e.medir_color(crudo, info["dur"], conservar)
    fcolor, ajustes = e.filtro_color(medida)

    base = os.path.splitext(salida)[0]
    dur = ass(tramos, base + ".ass")
    if not 10 <= dur <= 30:
        sys.stderr.write(f"AVISO: el corto dura {dur:.1f} s; la regla es de 10 a 30 s.\n")

    # Cada tramo entra como su propia entrada con búsqueda (-ss), así ffmpeg no guarda
    # en memoria los cuadros entre un tramo y otro.
    entradas = []
    for tr in tramos:
        entradas += ["-ss", f"{tr['desde']:.3f}", "-t", f"{tr['hasta'] - tr['desde']:.3f}", "-i", crudo]
    n = len(tramos)
    if not con_audio:
        # Pista de audio en silencio: algunas redes rechazan videos sin audio.
        entradas += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    partes = []
    for k in range(n):
        partes.append(f"[{k}:v]fps={fps},setpts=PTS-STARTPTS[v{k}]")
        if con_audio:
            partes.append(f"[{k}:a]asetpts=PTS-STARTPTS[a{k}]")
    if con_audio:
        partes.append("".join(f"[v{k}][a{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
    else:
        partes.append("".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0[vc]")
    partes.append(f"[vc]{fcolor},format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv[vg]")
    partes.append("[vg]split[fa][fb]")
    partes.append(f"[fa]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.10[fondo]")
    partes.append(f"[fb]scale={W}:-2[frente]")
    partes.append("[fondo][frente]overlay=(W-w)/2:(H-h)/2[vf]")
    partes.append(f"[vf]ass='{base}.ass'[vs]")
    if con_audio:
        partes.append("[ac]loudnorm=I=-14:TP=-2[ao]")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + entradas
    cmd += ["-filter_complex", ";".join(partes), "-map", "[vs]"]
    if con_audio:
        cmd += ["-map", "[ao]", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-map", f"{n}:a", "-c:a", "aac", "-b:a", "128k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", str(fps),
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-movflags", "+faststart", salida]
    e.correr(cmd)
    rep = {"titulo": ficha.get("titulo"), "duracion": round(dur, 2), "tramos": len(tramos),
           "audio": "juego" if con_audio else "sin", "color": ajustes}
    json.dump(rep, open(base + ".json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
