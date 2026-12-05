#!/usr/bin/env python3
"""Arma un Reel vertical (1080x1920) de una escena con diálogo del juego, a partir de una ficha JSON.

Uso:
  python3 armar_reel.py ficha.json crudo.mp4 salida.mp4 [--rapido]

--rapido hace una vista previa a 540x960 para el storyboard.

Qué hace (hoja de marca Hex Records):
1. Gancho: el tramo "gancho" va primero, aunque en el crudo esté después.
2. Pausas: en los tramos con diálogo, cada silencio de voz de más de "pausa" segundos
   se acorta y deja "pad" segundos a cada lado (con pausa 0.1 y pad 0.05, ninguna pausa
   pasa de 0.1 s). Los tramos con "accion": true no se cortan (rescate, explosiones).
3. Cuadro: recorta el juego ("recorte", en píxeles del crudo) para quitar el minimapa,
   los avisos de la orilla y los subtítulos chicos del juego. Va al centro, con el
   mismo cuadro desenfocado y oscurecido de fondo.
4. Subtítulos: el texto del juego ("lineas"), grande, en bloques de pocas palabras,
   Inter Black blanco con contorno negro; lo que va entre *asteriscos* sale en aqua.
5. Gráficos: "aro" (círculo aqua que señala algo), "numero" (cifra en caja aqua),
   "punch" (acercamiento de 12 % en un remate), barra de avance aqua y la marca "GTA 6".
6. Audio: el del juego (el diálogo es el contenido), normalizado a -14 LUFS. La música
   NO se quema: se agrega en la app al publicar (ver docs/musica-y-monetizacion.md).

Todos los tiempos de la ficha van en segundos del crudo; el script los pasa al Reel.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import editar_clip as e  # noqa: E402

W, H = 1080, 1920
AQUA = "&H00DFE87E"
OSCURO = "&H00110F0C"
PASO = 0.02


def voz_db(crudo):
    a = subprocess.run(["ffmpeg", "-v", "error", "-i", crudo, "-vn", "-ac", "1", "-ar", "16000",
                        "-af", "highpass=f=300,lowpass=f=3400", "-f", "s16le", "-"],
                       capture_output=True, check=True).stdout
    x = np.frombuffer(a, np.int16).astype(np.float32) / 32768
    n = int(16000 * PASO)
    k = len(x) // n
    return 20 * np.log10(np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-6)


def piezas_de(tramo, db, pausa, pad, lineas):
    """Parte un tramo en piezas sin las pausas de voz.

    Pausa = silencio de voz entre una frase y otra. Dentro de una frase (de que sale el
    subtítulo hasta que sale el siguiente) solo se quitan silencios de más de 0.35 s:
    entre palabras siempre hay huecos cortos y cortarlos rompe las palabras.
    """
    a, b = tramo["desde"], tramo["hasta"]
    if tramo.get("accion"):
        return [(a, b)]
    seg = db[int(a / PASO):int(b / PASO)]
    suave = np.convolve(seg, np.ones(5) / 5, mode="same")
    voz = suave > np.percentile(seg, 15) + 6
    # Ventanas donde alguien está diciendo una frase.
    frase = np.zeros(len(voz), bool)
    for i, ln in enumerate(lineas):
        fin = ln.get("fin") or (lineas[i + 1]["t"] if i + 1 < len(lineas) else ln["t"] + 3)
        ka, kb = int((ln["t"] - a) / PASO), int((fin - a) / PASO)
        if kb > 0 and ka < len(voz):
            frase[max(0, ka):min(len(voz), kb)] = True
    quitar = []
    k, n = 0, len(voz)
    while k < n:
        if voz[k]:
            k += 1
            continue
        j = k
        while j < n and not voz[j]:
            j += 1
        ta, tb = a + k * PASO, a + j * PASO
        dentro = frase[k:j].mean() > 0.5 and 0 < k and j < n
        limite = 0.35 if dentro else pausa
        if tb - ta > limite + 2 * pad:
            quitar.append((ta + pad if k > 0 else ta, tb - pad if j < n else tb))
        k = j
    # El inicio de cada frase (0.8 s desde que sale su subtítulo) nunca se corta: hay
    # voces bajas (Jason murmura) que la banda de voz no distingue del fuego.
    protegido = [(ln["t"] - 0.05, ln["t"] + 0.8) for ln in lineas]
    recortado = []
    for qa, qb in quitar:
        partes = [(qa, qb)]
        for pa, pb in protegido:
            nuevas = []
            for x, y in partes:
                if pb <= x or pa >= y:
                    nuevas.append((x, y))
                    continue
                if pa - x > pausa:
                    nuevas.append((x, pa))
                if y - pb > pausa:
                    nuevas.append((pb, y))
            partes = nuevas
        recortado += partes
    quitar = recortado
    piezas, ini = [], a
    for qa, qb in quitar:
        piezas.append((ini, qa))
        ini = qb
    piezas.append((ini, b))
    # Una pieza de menos de 0.3 s es un chasquido o una sílaba suelta: se une con lo de al lado.
    unidas = []
    for pa, pb in piezas:
        if pb - pa <= 0:
            continue
        if unidas and (pb - pa < 0.3 or unidas[-1][1] - unidas[-1][0] < 0.3) and pa - unidas[-1][1] < 0.5:
            unidas[-1] = (unidas[-1][0], pb)
        else:
            unidas.append((pa, pb))
    return unidas


def mapa(piezas):
    """[(src_a, src_b, out_a)] en el orden del Reel."""
    out, t = [], 0.0
    for a, b in piezas:
        out.append((a, b, t))
        t += b - a
    return out, t


def a_salida(m, t, fin=False, desde=0):
    """Segundo del crudo -> segundo del Reel. Si cae en un corte, va al borde más cercano.
    "desde" es la primera pieza a buscar (para que el fin de una frase no caiga antes de
    su inicio cuando el gancho repite el orden)."""
    mejor = None
    for a, b, o in m[desde:]:
        if a <= t < b or (fin and t == b):
            return o + t - a
        # Dentro de un corte: el inicio de la siguiente pieza (o el fin de la anterior).
        if fin and b < t and (mejor is None or b > mejor[0]):
            mejor = (b, o + b - a)
        if not fin and a > t and (mejor is None or a < mejor[0]):
            mejor = (a, o)
    return mejor[1] if mejor else None


def bloques(texto, max_chars=18, max_pal=4):
    """Parte una frase en bloques cortos para leer de un vistazo."""
    pal = texto.split()
    out, cur = [], []
    for p in pal:
        prueba = " ".join(cur + [p]).replace("*", "")
        if cur and (len(prueba) > max_chars or len(cur) >= max_pal):
            out.append(" ".join(cur))
            cur = []
        cur.append(p)
        # Un signo de fin de frase cierra el bloque.
        if re.search(r"[.?!,]$", p.replace("*", "")) and len(" ".join(cur)) > 6:
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    # Arregla asteriscos partidos entre bloques.
    fix, abierto = [], False
    for bl in out:
        if abierto:
            bl = "*" + bl
        abierto = bl.count("*") % 2 == 1
        if abierto:
            bl += "*"
        fix.append(bl)
    return fix


def color_clave(t):
    t = t.replace("{", "(").replace("}", ")")
    return re.sub(r"\*([^*]+)\*", lambda m: "{\\c" + AQUA + "&}" + m.group(1) + "{\\c&H00FFFFFF&}", t)


def circulo(r):
    """Trazo de un círculo en dibujo ASS (cuatro curvas)."""
    k = 0.5523 * r
    return (f"m {r} 0 b {r + k} 0 {2 * r} {r - k} {2 * r} {r} b {2 * r} {r + k} {r + k} {2 * r} {r} {2 * r} "
            f"b {r - k} {2 * r} 0 {r + k} 0 {r} b 0 {r - k} {r - k} 0 {r} 0")


def escribir_ass(ruta, ficha, m, dur, cuadro):
    x0, y0_juego, esc, alto = cuadro
    sub_y = y0_juego + alto + 150  # bloque de subtítulos, abajo del cuadro del juego
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Inter Black,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,7,5,5,50,50,0,1
Style: Marca,Inter Black,54,{AQUA},{AQUA},&H00000000,&H00000000,0,0,0,0,100,100,12,0,1,0,0,5,0,0,0,1
Style: Numero,Inter Black,110,{OSCURO},{OSCURO},{AQUA},{AQUA},0,0,0,0,100,100,0,0,3,22,0,5,0,0,0,1
Style: Aro,Inter Black,10,&HFF000000,&HFF000000,{AQUA},&H00000000,0,0,0,0,100,100,0,0,1,9,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    T = e.ass_tiempo
    filas = []
    etiqueta = ficha.get("etiqueta", "GTA 6")
    if etiqueta:
        filas.append(f"Dialogue: 1,{T(0)},{T(dur)},Marca,,0,0,0,,{{\\pos({W // 2},{y0_juego - 70})}}{etiqueta}")
    pop = r"{\fad(40,0)\fscx80\fscy80\t(0,120,\fscx100\fscy100)}"
    lineas = ficha.get("lineas", [])
    for i, ln in enumerate(lineas):
        ini = a_salida(m, ln["t"])
        if ini is None:
            continue
        k0 = max(i for i, (a, b, o) in enumerate(m) if o <= ini + 1e-6)
        fin_src = ln.get("fin") or (lineas[i + 1]["t"] if i + 1 < len(lineas) else ln["t"] + 3)
        # El fin se busca en las piezas que siguen en orden, sin saltar a otro tramo.
        tramo = [m[k0]]
        for p in m[k0 + 1:]:
            if p[0] < tramo[-1][1] or p[0] - tramo[-1][1] > 1.5:
                break
            tramo.append(p)
        fin = a_salida(tramo, min(fin_src, tramo[-1][1]), fin=True)
        if ini is None or fin is None or fin - ini < 0.2:
            continue
        bls = bloques(ln["texto"])
        pesos = [max(4, len(b.replace("*", ""))) for b in bls]
        t = ini
        for bl, p in zip(bls, pesos):
            d = (fin - ini) * p / sum(pesos)
            texto = color_clave(bl.upper())
            visible = re.sub(r"\{[^}]*\}", "", texto)
            tam = min(96, int(1000 / (0.62 * max(len(visible), 1))))
            filas.append(f"Dialogue: 2,{T(t)},{T(t + d)},Sub,,0,0,0,,{{\\pos({W // 2},{sub_y})\\fs{tam}}}{pop}{texto}")
            t += d
    for g in ficha.get("graficos", []):
        ini = a_salida(m, g["t"])
        if ini is None:
            continue
        fin = ini + g.get("dur", 1.2)
        if g["tipo"] == "aro":
            r = g.get("r", 110)
            x = x0 + (g["x"] - ficha["recorte"][0]) * esc - r
            y = y0_juego + (g["y"] - ficha["recorte"][1]) * esc - r
            filas.append(f"Dialogue: 3,{T(ini)},{T(fin)},Aro,,0,0,0,,"
                         f"{{\\pos({x:.0f},{y:.0f})\\org({x + r:.0f},{y + r:.0f})\\fad(60,120)"
                         f"\\fscx60\\fscy60\\t(0,160,\\fscx100\\fscy100)\\p1}}{circulo(r)}")
        elif g["tipo"] == "numero":
            y = g.get("y_salida", y0_juego + alto // 2)
            filas.append(f"Dialogue: 4,{T(ini)},{T(fin)},Numero,,0,0,0,,{{\\pos({W // 2},{y})\\fad(40,120)"
                         f"\\fscx60\\fscy60\\t(0,140,\\fscx108\\fscy108)\\t(140,240,\\fscx100\\fscy100)}}{g['texto']}")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(cab + "\n".join(filas) + "\n")


def imagen_titulo(texto, ruta):
    """Título en caja aqua (texto oscuro, Inter Black) con emoji a color, como PNG con
    transparencia. Se hace con Pillow porque libass no dibuja emojis a color."""
    from PIL import Image, ImageDraw, ImageFont
    letra = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf", 84)
    emoji = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    partes = re.findall(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]\ufe0f?|[^\U0001F000-\U0001FAFF\u2600-\u27BF]+", texto)
    trozos = []
    for p in partes:
        if re.match(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", p):
            im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((0, 0), p, font=emoji, embedded_color=True)
            im = im.crop(im.getbbox()).resize((92, 92), Image.LANCZOS)
            trozos.append(im)
        else:
            caja = letra.getbbox(p)
            im = Image.new("RGBA", (caja[2] + 4, 110), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((0, 8), p, font=letra, fill=(12, 16, 17, 255))
            trozos.append(im)
    ancho = sum(t.width for t in trozos) + 12 * (len(trozos) - 1)
    escala = min(1.0, 940 / (ancho + 80))
    lienzo = Image.new("RGBA", (ancho + 80, 150), (126, 232, 223, 255))
    x = 40
    for t in trozos:
        lienzo.alpha_composite(t, (x, (150 - t.height) // 2 - (6 if t.height > 100 else 0)))
        x += t.width + 12
    if escala < 1:
        lienzo = lienzo.resize((int(lienzo.width * escala), int(lienzo.height * escala)), Image.LANCZOS)
    lienzo.save(ruta)
    return lienzo.size


def main():
    ficha_ruta, crudo, salida = sys.argv[1:4]
    rapido = "--rapido" in sys.argv
    ficha = json.load(open(ficha_ruta, encoding="utf-8"))
    info = e.info(crudo)
    pausa, pad = ficha.get("pausa", 0.1), ficha.get("pad", 0.05)
    db = voz_db(crudo)

    tramos = ([dict(ficha["gancho"], gancho=True)] if ficha.get("gancho") else []) + ficha["tramos"]
    piezas = []
    for tr in tramos:
        tr["hasta"] = min(tr["hasta"], info["dur"] - 0.05)
        piezas += piezas_de(tr, db, pausa, pad, ficha.get("lineas", []))
    m, dur = mapa(piezas)
    quitado = sum(tr["hasta"] - tr["desde"] for tr in tramos) - dur

    # Cuadro del juego recortado, a lo ancho del Reel.
    rx, ry, rw, rh = ficha["recorte"][0], ficha["recorte"][1], ficha["recorte"][2] - ficha["recorte"][0], \
        ficha["recorte"][3] - ficha["recorte"][1]
    esc = W / rw
    alto = int(round(rh * esc / 2)) * 2
    y0 = (H - alto) // 2 - ficha.get("subir", 60)
    base = os.path.splitext(salida)[0]
    escribir_ass(base + ".ass", ficha, m, dur, (0, y0, esc, alto))

    conservar = [[a, b] for a, b, _ in m]
    fcolor, ajustes = e.filtro_color(e.medir_color(crudo, info["dur"], conservar), ficha.get("look", e.LOOK_DEFECTO))
    fps = 30 if rapido else (60 if info["fps"] >= 45 else 30)

    # Acercamientos (punch), en tiempo del Reel.
    punch = []
    for a, b in ficha.get("punch", []):
        oa, ob = a_salida(m, a), a_salida(m, b, fin=True)
        if oa is not None and ob is not None:
            punch.append((oa, ob))
    z = "1" + "".join(f"+0.12*min(1,(t-{a:.3f})/0.25)*between(t,{a:.3f},{b:.3f})" for a, b in punch)

    entradas, partes = [], []
    for k, (a, b, _) in enumerate(m):
        entradas += ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", crudo]
    n = len(m)
    # Micro fundido de audio en cada pieza para que los cortes no truenen.
    for k, (a, b, _) in enumerate(m):
        d = b - a
        partes.append(f"[{k}:v]fps={fps},setpts=PTS-STARTPTS,trim=duration={d:.3f}[v{k}]")
        partes.append(f"[{k}:a]asetpts=PTS-STARTPTS,atrim=duration={d:.3f},"
                      f"afade=t=in:d=0.012,afade=t=out:st={max(0, d - 0.012):.3f}:d=0.012[a{k}]")
    partes.append("".join(f"[v{k}][a{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
    partes.append(f"[vc]{fcolor},format=yuv420p,split[fx][jx]")
    partes.append(f"[fx]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                  f"boxblur=30:2,eq=brightness=-0.22[fondo]")
    partes.append(f"[jx]crop={rw}:{rh}:{rx}:{ry},scale=w='{W}*({z})':h='{alto}*({z})':eval=frame,"
                  f"crop={W}:{alto}:(iw-{W})/2:(ih-{alto})/2[juego]")
    partes.append(f"[fondo][juego]overlay=0:{y0},setsar=1,"
                  f"drawbox=x=0:y={y0 + alto}:w='{W}*t/{dur:.3f}':h=8:color=0x7ee8df:t=fill[vb]")
    titulo = ficha.get("titulo_en_video")
    if titulo:
        tw, th = imagen_titulo(titulo["texto"], base + "_titulo.png")
        td = titulo.get("dur", 3.0)
        entradas += ["-loop", "1", "-t", f"{td:.3f}", "-i", base + "_titulo.png"]
        ty = titulo.get("y", max(220, y0 - 70 - 90 - th))
        partes.append(f"[{n}:v]fps={fps},format=rgba,fade=t=in:st=0:d=0.15:alpha=1,"
                      f"fade=t=out:st={td - 0.3:.3f}:d=0.3:alpha=1[tit]")
        partes.append(f"[vb][tit]overlay=(W-w)/2:{ty}:eof_action=pass[vt]")
        fuente_vb = "vt"
    else:
        fuente_vb = "vb"
    partes.append(f"[{fuente_vb}]setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv,"
                  f"ass='{base}.ass'" + (",scale=540:960" if rapido else "") + "[vs]")
    partes.append("[ac]loudnorm=I=-14:TP=-1.5:LRA=11[ao]")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + entradas
    cmd += ["-filter_complex", ";".join(partes), "-map", "[vs]", "-map", "[ao]",
            "-c:a", "aac", "-b:a", "160k", "-c:v", "libx264",
            "-preset", "veryfast" if rapido else "medium", "-crf", "26" if rapido else "20",
            "-r", str(fps), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-movflags", "+faststart", salida]
    e.correr(cmd)
    rep = {"titulo": ficha.get("titulo"), "duracion": round(dur, 2), "piezas": n,
           "segundos_quitados_por_pausas": round(quitado, 2), "color": ajustes,
           "mapa": [[round(a, 2), round(b, 2), round(o, 2)] for a, b, o in m]}
    json.dump(rep, open(base + ".json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: v for k, v in rep.items() if k != "mapa"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
