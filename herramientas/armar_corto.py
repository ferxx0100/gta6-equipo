#!/usr/bin/env python3
"""Arma un corto vertical de solo texto a partir de una ficha JSON.

Uso:
  python3 armar_corto.py ficha.json crudo.mp4 salida.mp4

La ficha dice qué tramos del crudo usar y qué texto va en cada uno:
  {
    "titulo": "El gym te da un tatuaje",
    "estilo": "caja",         # "caja" (por defecto), "clave" o "doble"
    "look": "vivo",           # color: "natural", "vivo" (por defecto), "cine" o "punch"
    "zoom": 1.3,              # agranda el cuadro del juego (1.0 = completo, recorta los lados).
                              # Cada tramo puede llevar su propio "zoom" (1.0 si un aviso del
                              # juego en la orilla es la prueba del dato).
    "audio": "sin",           # "sin" (por defecto) o "juego"
    "tramos": [
      {"desde": 146.3, "hasta": 148.8, "texto": "EL GYM DE GTA 6\\nTE DA UN *TATUAJE*", "zoom": 1.0},
      {"desde": 30.0,  "hasta": 34.5,  "texto": "PRESS DE BANCA", "sub": "10 REPETICIONES"}
    ]
  }

Estilos de texto (Inter Black, mayúsculas, arriba del cuadro del juego):
- clave: blanco con contorno y sombra; lo que va entre *asteriscos* sale en aqua.
- caja: texto oscuro sobre una caja aqua (#7ee8df, el color de Hex Records).
- doble: frase grande en blanco y debajo una línea más chica en aqua ("sub").
Cada texto entra con un pequeño salto (crece de 85 % a 100 % en 0.15 s).

Reglas del canal que aplica (ver CONTEXTO.md y la guía de estrategia):
- Corto de solo texto: 10 a 30 s, con texto propio en español (en los cortos sí va
  texto quemado; en los clips con voz, no).
- Sin audio del juego por defecto: la radio o la música del juego traen reclamos de
  Content ID. Quien publica pone un sonido de la biblioteca de cada red.
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import editar_clip as e  # noqa: E402

W, H = 1080, 1920
AQUA = "&H00DFE87E"     # #7ee8df en formato ASS (azul, verde, rojo)
OSCURO = "&H00110F0C"   # #0c1011
POP = r"{\fad(60,0)\fscx85\fscy85\t(0,150,\fscx100\fscy100)}"

ESTILOS = f"""Style: Clave,Inter Black,104,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,6,8,60,60,{{mv}},1
Style: Caja,Inter Black,92,{OSCURO},{OSCURO},{AQUA},{AQUA},0,0,0,0,100,100,0,0,3,18,0,8,60,60,{{mv}},1
Style: Doble,Inter Black,118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,8,6,8,60,60,{{mv}},1
Style: DobleSub,Inter ExtraBold,72,{AQUA},{AQUA},&H00000000,&H90000000,0,0,0,0,100,100,2,0,1,5,4,8,60,60,{{mvs}},1
"""


def limpiar(texto):
    return texto.upper().replace("{", "(").replace("}", ")").replace("\n", "\\N")


def marcar(texto, estilo):
    """*palabra* sale en aqua (en "caja" no hace falta: toda la caja es aqua)."""
    if estilo == "caja":
        return texto.replace("*", "")
    return re.sub(r"\*([^*]+)\*", lambda m: "{\\c" + AQUA + "&}" + m.group(1) + "{\\c&H00FFFFFF&}", texto)


TAMANO = {"Clave": 104, "Caja": 92, "Doble": 118, "DobleSub": 72}


def ajustar(texto, nombre):
    """Achica la letra si la línea más larga no cabe en el ancho (960 px útiles).
    En Inter Black, una mayúscula mide en promedio 0.62 veces el tamaño de la letra."""
    visible = re.sub(r"\{[^}]*\}", "", texto).replace("*", "")
    largo = max(len(l) for l in visible.split("\\N"))
    tam = min(TAMANO[nombre], int(960 / (0.62 * max(largo, 1))))
    return ("{\\fs%d}" % tam if tam < TAMANO[nombre] else "") + texto


def ass(tramos, ruta, estilo, alto_juego):
    # El texto va centrado en la franja de arriba, entre el borde y el cuadro del juego.
    arriba = (H - alto_juego) // 2
    mv = max(120, arriba // 2 - 110)
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{ESTILOS.format(mv=mv, mvs=mv + 300)}
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    nombre = {"clave": "Clave", "caja": "Caja", "doble": "Doble"}[estilo]
    t = 0.0
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(cab)
        for tr in tramos:
            d = tr["hasta"] - tr["desde"]
            ini, fin = e.ass_tiempo(t), e.ass_tiempo(t + d)
            texto = tr.get("texto", "")
            if texto:
                f.write(f"Dialogue: 0,{ini},{fin},{nombre},,0,0,0,,{POP}{ajustar(marcar(limpiar(texto), estilo), nombre)}\n")
            if estilo == "doble" and tr.get("sub"):
                f.write(f"Dialogue: 0,{ini},{fin},DobleSub,,0,0,0,,{POP}{ajustar(limpiar(tr['sub']).replace('*', ''), 'DobleSub')}\n")
            elif tr.get("sub"):
                # En los otros estilos, "sub" va como segunda línea del mismo texto.
                f.write(f"Dialogue: 0,{ini},{fin},{nombre},,0,0,{mv + 240},,{POP}"
                        f"{ajustar(marcar(limpiar(tr['sub']), estilo), nombre)}\n")
            t += d
    return t


def main():
    ficha_ruta, crudo, salida = sys.argv[1:4]
    ficha = json.load(open(ficha_ruta, encoding="utf-8"))
    tramos = ficha["tramos"]
    estilo = ficha.get("estilo", "caja")
    look = ficha.get("look", e.LOOK_DEFECTO)
    zoom = max(1.0, min(1.8, float(ficha.get("zoom", 1.3))))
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
    fcolor, ajustes = e.filtro_color(medida, look)

    # Cuadro del juego: ancho W*zoom, recortado a W. Con zoom 1.3 ocupa 41 % del alto.
    alto_juego = int(round(W * zoom * info["h"] / info["w"] / 2)) * 2
    base = os.path.splitext(salida)[0]
    dur = ass(tramos, base + ".ass", estilo, alto_juego)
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
    color = f"{fcolor},format=yuv420p"
    for k, tr in enumerate(tramos):
        # Cada tramo se arma completo en vertical (fondo desenfocado y cuadro del juego con
        # su propio zoom) y luego se unen. Así un tramo puede ir sin zoom para que se vea
        # entero un aviso del juego que está en la orilla.
        z = max(1.0, min(1.8, float(tr.get("zoom", zoom))))
        alto = int(round(W * z * info["h"] / info["w"] / 2)) * 2
        partes.append(f"[{k}:v]fps={fps},setpts=PTS-STARTPTS,{color},split[a{k}x][b{k}x]")
        partes.append(f"[a{k}x]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                      f"boxblur=30:2,eq=brightness=-0.18[f{k}]")
        partes.append(f"[b{k}x]scale=-2:{alto},crop={W}:{alto}[g{k}]")
        partes.append(f"[f{k}][g{k}]overlay=(W-w)/2:(H-h)/2,setsar=1[v{k}]")
        if con_audio:
            partes.append(f"[{k}:a]asetpts=PTS-STARTPTS[a{k}]")
    if con_audio:
        partes.append("".join(f"[v{k}][a{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
    else:
        partes.append("".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0[vc]")
    partes.append("[vc]setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv[vf]")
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
           "estilo": estilo, "zoom": zoom, "audio": "juego" if con_audio else "sin", "color": ajustes}
    json.dump(rep, open(base + ".json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
