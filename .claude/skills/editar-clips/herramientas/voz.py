#!/usr/bin/env python3
"""Narración con Kokoro (voz por IA, licencia Apache 2.0) y el tiempo de cada palabra.

Uso: voz.py <carpeta de trabajo> [--sin-whisper]

Lee plan.json (frases, voz, velocidad, pronuncia, pausa) y deja:
- voz.wav: toda la narración en una sola toma, a 24 kHz.
- tiempos.json: cuándo empieza y termina cada frase y cada palabra (para los subtítulos).

Los tiempos salen de faster-whisper sobre la propia voz. Si no está, se reparten por sílabas.
Nunca regeneres una voz que ya salió bien: si voz.wav existe, borra el archivo a propósito.
"""
import sys, os, re, argparse, difflib
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from comun import BASE, leer_json, guardar_json, normal, silabas

# Cómo lo dice Kokoro (el subtítulo muestra el texto original).
PRONUNCIA = {"Jason": "Yéison", "GTA": "ge te a", "Lucia": "Lucía", "NPC": "ene pe ce",
             "Vice City": "Vais Siti", "Leonida": "Leónida", "Ok": "okey"}


def palabras(texto):
    return [w for w in texto.split() if normal(w) or re.search(r"\d", w)]


def para_tts(texto, extra):
    tabla = dict(PRONUNCIA)
    tabla.update(extra or {})
    for k in sorted(tabla, key=len, reverse=True):
        texto = re.sub(rf"(?<!\w){re.escape(k)}(?!\w)", tabla[k], texto)
    return texto


def recortar(a, sr):
    nz = np.where(np.abs(a) > 0.01)[0]
    if not len(nz):
        return a
    return a[max(nz[0] - int(sr * 0.01), 0): nz[-1] + int(sr * 0.08)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--sin-whisper", action="store_true")
    a = ap.parse_args()
    plan = leer_json(os.path.join(a.carpeta, "plan.json"))
    frases = plan["frases"]
    voz = plan.get("voz", "em_alex")
    vel = float(plan.get("velocidad_voz", 1.08))
    pausa = min(0.8, float(plan.get("pausa", 0.22)))

    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(BASE, "modelos", "kokoro-v1.0.onnx"), os.path.join(BASE, "modelos", "voices-v1.0.bin"))

    partes, tiempos, t, sr = [], [], 0.0, 24000
    for i, f in enumerate(frases):
        audio, sr = k.create(para_tts(f["texto"], plan.get("pronuncia")), voice=voz, speed=vel, lang="es")
        audio = recortar(np.asarray(audio, dtype=np.float32), sr)
        d = len(audio) / sr
        ws = palabras(f["texto"])
        pesos = np.array([silabas(w) + 0.35 for w in ws], dtype=float)
        bordes = np.concatenate([[0], np.cumsum(pesos)]) / pesos.sum() * d
        tiempos.append({"texto": f["texto"], "ini": round(t, 3), "fin": round(t + d, 3),
                        "palabras": [{"w": w, "ini": round(t + bordes[j], 3), "fin": round(t + bordes[j + 1], 3)}
                                     for j, w in enumerate(ws)]})
        partes.append(audio)
        t += d
        if i < len(frases) - 1:
            hueco = float(f.get("pausa_despues", pausa))
            partes.append(np.zeros(int(sr * hueco), dtype=np.float32))
            t += hueco
        print(f"{i:02d} {d:5.2f}s  {f['texto']}")

    y = np.concatenate(partes)
    ruta = os.path.join(a.carpeta, "voz.wav")
    sf.write(ruta, y, sr)
    total = len(y) / sr

    metodo = "silabas"
    if not a.sin_whisper:
        try:
            from faster_whisper import WhisperModel
            os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
            m = WhisperModel("base", device="cpu", compute_type="int8")
            segs, _ = m.transcribe(ruta, language="es", word_timestamps=True, beam_size=1,
                                   initial_prompt=" ".join(f["texto"] for f in frases)[:800])
            oidas = [(normal(w.word), w.start, w.end) for s in segs for w in (s.words or []) if normal(w.word)]
            nuestras = [(fi, wi, normal(p["w"])) for fi, fr in enumerate(tiempos) for wi, p in enumerate(fr["palabras"])]
            sm = difflib.SequenceMatcher(a=[n for _, _, n in nuestras], b=[o[0] for o in oidas], autojunk=False)
            casadas = 0
            for bl in sm.get_matching_blocks():
                for j in range(bl.size):
                    fi, wi, _ = nuestras[bl.a + j]
                    _, ini, fin = oidas[bl.b + j]
                    fr = tiempos[fi]
                    if fr["ini"] - 0.3 <= ini <= fr["fin"] + 0.3:
                        fr["palabras"][wi]["ini"], fr["palabras"][wi]["fin"] = round(ini, 3), round(fin, 3)
                        fr["palabras"][wi]["oida"] = True
                        casadas += 1
            # las palabras que whisper no oyó se reparten entre sus vecinas que sí
            for fr in tiempos:
                ps = fr["palabras"]
                i = 0
                while i < len(ps):
                    if ps[i].get("oida"):
                        i += 1
                        continue
                    j = i
                    while j < len(ps) and not ps[j].get("oida"):
                        j += 1
                    t0 = ps[i - 1]["fin"] if i > 0 else fr["ini"]
                    t1 = ps[j]["ini"] if j < len(ps) else fr["fin"]
                    pesos = np.array([silabas(p["w"]) + 0.35 for p in ps[i:j]], dtype=float)
                    b = t0 + np.concatenate([[0], np.cumsum(pesos)]) / pesos.sum() * max(t1 - t0, 0.05 * (j - i))
                    for k, p in enumerate(ps[i:j]):
                        p["ini"], p["fin"] = round(b[k], 3), round(b[k + 1], 3)
                    i = j
                for p in ps:
                    p.pop("oida", None)
            # deja los tiempos en orden dentro de cada frase
            for fr in tiempos:
                prev = fr["ini"]
                for p in fr["palabras"]:
                    p["ini"] = round(max(p["ini"], prev), 3)
                    p["fin"] = round(max(p["fin"], p["ini"] + 0.05), 3)
                    prev = p["ini"]
            metodo = f"whisper ({casadas} de {len(nuestras)} palabras)"
        except Exception as e:  # sin whisper, se queda el reparto por sílabas
            print("whisper no corrió:", e)

    guardar_json(os.path.join(a.carpeta, "tiempos.json"),
                 {"dur": round(total, 3), "sr": sr, "voz": voz, "metodo": metodo, "frases": tiempos})
    print(f"voz.wav {total:.2f}s · tiempos por {metodo}")


if __name__ == "__main__":
    main()
