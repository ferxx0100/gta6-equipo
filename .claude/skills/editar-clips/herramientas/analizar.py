#!/usr/bin/env python3
"""Analiza un clip crudo para decidir qué se queda, qué se acelera y qué se corta.

Uso: analizar.py <video> <carpeta de salida> [--cada 3]

Deja en la carpeta:
- analisis.json: duración, cortes de escena, tramos (con su movimiento y su audio),
  partes quietas (pausas), pantallas negras (cargas, "Moriste") y tramos largos.
- hoja-01.jpg, hoja-02.jpg…: 20 cuadros por hoja, uno cada N segundos, con su segundo
  escrito arriba a la izquierda. Claude las mira para entender el clip.
"""
import sys, os, subprocess, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from comun import duracion, letra, guardar_json

FPS_A = 8            # cuadros por segundo para medir movimiento
MW, MH = 96, 54      # tamaño chico para medir


def cuadros_grises(video):
    cmd = ["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={FPS_A},scale={MW}:{MH},format=gray",
           "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, MH, MW).astype(np.float32)


def energia_audio(video, ventana=0.5):
    cmd = ["ffmpeg", "-v", "error", "-i", video, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return np.array([])
    a = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    n = int(8000 * ventana)
    k = len(a) // n
    if k == 0:
        return np.array([])
    rms = np.sqrt((a[: k * n].reshape(k, n) ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-9)


def rachas(mascara, paso, minimo):
    """[(desde, hasta)] donde la máscara es verdadera al menos `minimo` segundos."""
    out, ini = [], None
    for i, v in enumerate(list(mascara) + [False]):
        if v and ini is None:
            ini = i
        elif not v and ini is not None:
            if (i - ini) * paso >= minimo:
                out.append((round(ini * paso, 2), round(i * paso, 2)))
            ini = None
    return out


def hojas(video, salida, cada, total):
    tw, th = 384, 216
    cmd = ["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps=1/{cada},scale={tw}:{th}",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, th, tw, 3)
    f = ImageFont.truetype(letra("Inter-Bold.otf"), 22)
    por, cols = 20, 5
    nombres = []
    for h0 in range(0, len(fr), por):
        grupo = fr[h0:h0 + por]
        filas = (len(grupo) + cols - 1) // cols
        hoja = Image.new("RGB", (cols * tw, filas * th), (0, 0, 0))
        d = ImageDraw.Draw(hoja)
        for i, c in enumerate(grupo):
            x, y = (i % cols) * tw, (i // cols) * th
            hoja.paste(Image.fromarray(c), (x, y))
            seg = (h0 + i) * cada
            txt = f"{int(seg // 60)}:{int(seg % 60):02d} ({seg:.0f}s)"
            d.rectangle([x, y, x + 150, y + 30], fill=(0, 0, 0))
            d.text((x + 6, y + 3), txt, font=f, fill=(255, 230, 0))
        nombre = os.path.join(salida, f"hoja-{h0 // por + 1:02d}.jpg")
        hoja.save(nombre, quality=82)
        nombres.append(os.path.basename(nombre))
    return nombres


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("salida")
    ap.add_argument("--cada", type=float, default=3.0, help="segundos entre cuadros de las hojas")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    total = duracion(a.video)

    g = cuadros_grises(a.video)
    dif = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2)) if len(g) > 1 else np.zeros(1)
    luz = g.mean(axis=(1, 2))
    mediana = float(np.median(dif)) if len(dif) else 0.0
    umbral_corte = max(28.0, 5 * mediana)
    cortes = [round((i + 1) / FPS_A, 2) for i, v in enumerate(dif) if v > umbral_corte]
    # junta cortes pegados (menos de medio segundo)
    limpios = []
    for c in cortes:
        if not limpios or c - limpios[-1] > 0.5:
            limpios.append(c)

    # movimiento por medio segundo (sin contar el salto de los cortes)
    mov = np.where(dif > umbral_corte, mediana, dif)
    paso = 0.5
    k = int(FPS_A * paso)
    n = len(mov) // k
    mov_ms = mov[: n * k].reshape(n, k).mean(axis=1) if n else np.zeros(0)
    luz_ms = luz[: n * k].reshape(n, k).mean(axis=1) if n else np.zeros(0)
    aud = energia_audio(a.video, paso)

    quieto = mov_ms < max(0.9, 0.35 * mediana)
    negro = luz_ms < 14
    quietos = rachas(quieto & ~negro, paso, 2.0)
    negros = rachas(negro, paso, 0.5)

    bordes = [0.0] + limpios + [round(total, 2)]
    tramos = []
    for i in range(len(bordes) - 1):
        d0, d1 = bordes[i], bordes[i + 1]
        if d1 - d0 < 0.2:
            continue
        s0, s1 = int(d0 / paso), max(int(d0 / paso) + 1, int(d1 / paso))
        m = float(mov_ms[s0:s1].mean()) if len(mov_ms[s0:s1]) else 0.0
        au = float(aud[s0:s1].mean()) if len(aud[s0:s1]) else None
        tramos.append({"desde": d0, "hasta": d1, "dur": round(d1 - d0, 2),
                       "movimiento": round(m, 2), "audio_db": None if au is None else round(au, 1),
                       "largo": d1 - d0 > 8})

    datos = {
        "video": os.path.abspath(a.video), "duracion": round(total, 2),
        "cortes_de_escena": limpios,
        "tramos": tramos,
        "quietos": [{"desde": x, "hasta": y} for x, y in quietos],
        "negros": [{"desde": x, "hasta": y} for x, y in negros],
        "movimiento_mediano": round(mediana, 2),
        "hojas": hojas(a.video, a.salida, a.cada, total),
        "cada": a.cada,
        "nota": "movimiento: diferencia media entre cuadros (0 a 255). Menos de 1 es casi quieto. "
                "Los tramos 'largo' pasan de 8 s sin corte: acelera (vel 2 a 4) o recorta.",
    }
    guardar_json(os.path.join(a.salida, "analisis.json"), datos)
    print(f"duración {total:.1f}s · {len(limpios)} cortes · {len(quietos)} quietos · "
          f"{len(negros)} negros · hojas: {', '.join(datos['hojas'])}")


if __name__ == "__main__":
    main()
