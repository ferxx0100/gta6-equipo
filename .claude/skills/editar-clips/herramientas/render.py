#!/usr/bin/env python3
"""Arma el video vertical final.

Uso: render.py <carpeta de trabajo> [--prueba SEGUNDOS]

La carpeta tiene plan.json (lo escribe Claude), voz.wav y tiempos.json (de voz.py).
Deja final.mp4 (o prueba.mp4 con --prueba) y revision.jpg: un cuadro cada 2 segundos
con su segundo escrito, para revisarlo a ojo antes de subirlo.

Formato (referencias de la carpeta "Referencias" de Drive):
- "Misiones": el juego llena casi toda la pantalla (caja de 1080x1420), con el mismo video
  borroso arriba y abajo; cortes rápidos; empuje lento de cámara en cada tramo; tramos
  acelerados con estela de movimiento; flechas rojas que caen y rebotan sobre el lugar.
- "Texto": la palabra importante grande, gruesa y sin remates, con degradado más fuerte en
  las puntas; el resto chiquito y fino, pegado arriba y abajo; sombra oscura suave; cada
  palabra cae desde arriba, se pasa un poquito y regresa como pelota, justo cuando la voz la dice.
"""
import sys, os, math, argparse, subprocess, threading, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from comun import letra, leer_json, duracion, medidas, tiene_audio, normal

W, H, FPS = 1080, 1920, 30
CAJA_Y, CAJA_H = 250, 1420          # caja del juego (de y=250 a y=1670)
DEGRADADOS = {                        # (centro, puntas): más fuerte en las puntas
    "amarillo": ((255, 246, 176), (255, 190, 0)),
    "verde": ((206, 255, 214), (34, 214, 112)),
    "rosa": ((255, 214, 236), (255, 72, 166)),
    "aqua": ((214, 255, 250), (60, 214, 200)),
}


def letra_o(*nombres):
    for n in nombres:
        try:
            return letra(n)
        except SystemExit:
            continue
    raise SystemExit(f"Falta la letra {nombres[0]}: corre herramientas/instalar.sh")


# ---------- animación ----------
REBOTE = [(0.0, -1.0), (0.55, 0.16), (0.78, -0.05), (1.0, 0.0)]  # cae, se pasa, regresa


def rebote(u):
    """Desplazamiento (en fracciones de la altura de caída) a la fracción u de la animación."""
    if u <= 0:
        return -1.0
    if u >= 1:
        return 0.0
    for (u0, v0), (u1, v1) in zip(REBOTE, REBOTE[1:]):
        if u <= u1:
            s = (u - u0) / (u1 - u0)
            s = s * s * (3 - 2 * s)
            return v0 + (v1 - v0) * s
    return 0.0


# ---------- dibujo ----------
def sombra_y_relleno(mascara, relleno, pad, sombra=0.75):
    """Sprite RGBA: sombra oscura suave alrededor y el texto encima."""
    w, h = mascara.size
    capa = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if sombra:
        for radio, fuerza, dy in ((14, sombra, 5), (3, 0.45, 2)):
            s = mascara.filter(ImageFilter.GaussianBlur(radio))
            s = s.point(lambda v, f=fuerza: int(v * f))
            negra = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            negra.putalpha(s)
            capa.alpha_composite(negra, dest=(0, dy) if dy < h else (0, 0), source=(0, 0, w, h - dy))
    texto = relleno.copy()
    texto.putalpha(mascara)
    capa.alpha_composite(texto)
    return capa


def degradado(w, h, centro, puntas):
    x = np.abs(np.linspace(-1, 1, w)) ** 1.6
    c = np.array(centro, float)[None, :] * (1 - x[:, None]) + np.array(puntas, float)[None, :] * x[:, None]
    # un poco más oscuro abajo, para que pese
    y = np.linspace(0, 1, h)[:, None, None]
    img = c[None, :, :] * (1 - 0.10 * y)
    rgba = np.concatenate([img, np.full((h, w, 1), 255.0)], axis=2).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def sprite_texto(txt, fuente, color=(255, 255, 255), grad=None, espaciado=0, pad=34, sombra=0.75):
    if espaciado:
        anchos = [fuente.getlength(c) for c in txt]
        ancho = sum(anchos) + espaciado * (len(txt) - 1)
    else:
        ancho = fuente.getlength(txt)
    asc, desc = fuente.getmetrics()
    w, h = int(ancho) + 2 * pad, asc + desc + 2 * pad
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    if espaciado:
        x = pad
        for c, a in zip(txt, anchos):
            d.text((x, pad), c, font=fuente, fill=255)
            x += a + espaciado
    else:
        d.text((pad, pad), txt, font=fuente, fill=255)
    relleno = degradado(w, h, *grad) if grad else Image.new("RGBA", (w, h), color + (255,))
    spr = sombra_y_relleno(m, relleno, pad, sombra)
    return spr, pad, asc + desc


def sprite_pastilla(txt, fuente, fondo=(255, 179, 0), tinta=(26, 18, 0), pad=26):
    tw = fuente.getlength(txt)
    asc, desc = fuente.getmetrics()
    bw, bh = int(tw + 36), asc + desc + 14
    w, h = bw + 2 * pad, bh + 2 * pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sm).rounded_rectangle([pad, pad + 3, pad + bw, pad + bh + 3], radius=bh // 2, fill=170)
    sombra = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sombra.putalpha(sm.filter(ImageFilter.GaussianBlur(8)))
    img.alpha_composite(sombra)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([pad, pad, pad + bw, pad + bh], radius=bh // 2, fill=fondo + (255,))
    d.text((pad + 18, pad + 6), txt, font=fuente, fill=tinta + (255,))
    return img


def sprite_flecha(color=(255, 45, 45)):
    """Flecha roja con orilla blanca, apuntando a la derecha. La punta queda en (largo, centro)."""
    k = 2
    L, s, hl, hw = 200, 30, 80, 58
    pad = 30
    w, h = (L + 2 * pad) * k, (2 * hw + 2 * pad) * k
    cy = h // 2
    pts = [(pad * k, cy - s * k // 2), ((pad + L - hl) * k, cy - s * k // 2), ((pad + L - hl) * k, cy - hw * k),
           ((pad + L) * k, cy), ((pad + L - hl) * k, cy + hw * k), ((pad + L - hl) * k, cy + s * k // 2),
           (pad * k, cy + s * k // 2)]
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    orilla = m.filter(ImageFilter.MaxFilter(13))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sm = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sm.putalpha(orilla.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.6)))
    img.alpha_composite(sm)
    blanca = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    blanca.putalpha(orilla)
    img.alpha_composite(blanca)
    roja = Image.new("RGBA", (w, h), color + (0,))
    roja.putalpha(m)
    img.alpha_composite(roja)
    img = img.resize((w // k, h // k), Image.LANCZOS)
    return img, (pad + L, (2 * hw + 2 * pad) // 2)  # punta, en el sprite chico


class Capa:
    """Un sprite que se pega con transparencia (guarda versiones atenuadas)."""

    def __init__(self, img):
        self.img = img
        self.cache = {}

    def con_alfa(self, a):
        n = int(round(max(0.0, min(1.0, a)) * 12))
        if n == 12:
            return self.img
        if n not in self.cache:
            im = self.img.copy()
            im.putalpha(im.getchannel("A").point(lambda v, f=n / 12: int(v * f)))
            self.cache[n] = im
        return self.cache[n]


def pegar(lienzo, spr, x, y):
    x, y = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(spr.width, W - x), min(spr.height, H - y)
    if sx1 > sx0 and sy1 > sy0:
        lienzo.alpha_composite(spr, dest=(x + sx0, y + sy0), source=(sx0, sy0, sx1, sy1))


# ---------- subtítulos estilo "Texto" ----------
def partir_frase(fr, clave, maximo=8):
    """Divide una frase larga en tarjetas de hasta `maximo` palabras."""
    ps = fr["palabras"]
    if len(ps) <= maximo:
        return [(ps, clave)]
    n = math.ceil(len(ps) / maximo)
    tam = math.ceil(len(ps) / n)
    return [(ps[i:i + tam], clave) for i in range(0, len(ps), tam)]


def indice_clave(ps, clave):
    if isinstance(clave, int) and 0 <= clave < len(ps):
        return clave
    if isinstance(clave, str) and clave.strip():
        objetivo = [normal(x) for x in clave.split()]
        for i, p in enumerate(ps):
            if normal(p["w"]) == objetivo[0]:
                return i
    largas = sorted(range(len(ps)), key=lambda i: -len(normal(ps[i]["w"])))
    return largas[0]


def limpia(w):
    return re.sub(r"[.,;:…]+$", "", w)


class Tarjetas:
    def __init__(self, tiempos, plan, total):
        self.f_chica = ImageFont.truetype(letra_o("Inter-Regular.otf"), int(plan.get("tam_chica", 52)))
        self.ruta_grande = letra_o("InterDisplay-Black.otf", "Inter-Black.otf")
        self.tam_grande = int(plan.get("tam_grande", 132))
        self.grad = DEGRADADOS.get(plan.get("color_clave", "amarillo"), DEGRADADOS["amarillo"])
        self.centro_y = int(plan.get("subtitulos_y", 1345))
        self.ancho_max = 920
        frases_plan = plan["frases"]
        piezas = []
        for i, fr in enumerate(tiempos["frases"]):
            clave = frases_plan[i].get("clave") if i < len(frases_plan) else None
            for ps, cl in partir_frase(fr, clave):
                if ps:
                    piezas.append((ps, cl, fr["fin"]))
        self.tarjetas = []
        for j, (ps, cl, fin_frase) in enumerate(piezas):
            ini = ps[0]["ini"] - 0.06
            sig = piezas[j + 1][0][0]["ini"] - 0.08 if j + 1 < len(piezas) else total + 1
            fin = min(sig, max(ps[-1]["fin"], fin_frase) + 0.6)
            self.tarjetas.append(self.armar(ps, cl, ini, fin))

    def armar(self, ps, clave, ini, fin):
        k = indice_clave(ps, clave)
        arriba, grande, abajo = ps[:k], ps[k], ps[k + 1:]
        espacio = self.f_chica.getlength(" ")
        piezas = []  # (Capa, x, y, aparece, altura_caida)

        # palabra grande (se achica si no cabe)
        tam = self.tam_grande
        while True:
            fg = ImageFont.truetype(self.ruta_grande, tam)
            if fg.getlength(limpia(grande["w"])) <= self.ancho_max or tam <= 64:
                break
            tam -= 6
        g_spr, g_pad, g_alto = sprite_texto(limpia(grande["w"]), fg, grad=self.grad, sombra=0.8)

        def lineas(palabras):
            out, actual, ancho = [], [], 0
            for p in palabras:
                wd = self.f_chica.getlength(limpia(p["w"]))
                if actual and ancho + espacio + wd > self.ancho_max:
                    out.append(actual)
                    actual, ancho = [], 0
                ancho += (espacio if actual else 0) + wd
                actual.append((p, wd))
            if actual:
                out.append(actual)
            return out

        asc, desc = self.f_chica.getmetrics()
        alto_chica = asc + desc
        la, lb = lineas(arriba), lineas(abajo)
        pegue = int(tam * 0.06)  # "pegado": el texto chico casi toca la palabra grande
        alto_total = len(la) * alto_chica + g_alto + len(lb) * alto_chica - 2 * pegue * (bool(la) + bool(lb)) / 2
        y = self.centro_y - alto_total / 2

        def poner_linea(linea, y):
            ancho = sum(wd for _, wd in linea) + espacio * (len(linea) - 1)
            x = (W - ancho) / 2
            for p, wd in linea:
                spr, pad, _ = sprite_texto(limpia(p["w"]), self.f_chica, sombra=0.85)
                piezas.append((Capa(spr), x - pad, y - pad, p["ini"] - 0.06, alto_chica * 0.9))
                x += wd + espacio

        for linea in la:
            poner_linea(linea, y)
            y += alto_chica
        if la:
            y -= pegue
        gw = fg.getlength(limpia(grande["w"]))
        piezas.append((Capa(g_spr), (W - gw) / 2 - g_pad, y - g_pad, grande["ini"] - 0.06, g_alto * 0.6))
        y += g_alto
        if lb:
            y -= pegue
        for linea in lb:
            poner_linea(linea, y)
            y += alto_chica
        return {"ini": ini, "fin": fin, "piezas": piezas}

    def dibujar(self, lienzo, t):
        dur = 0.32
        for tj in self.tarjetas:
            if not (tj["ini"] <= t < tj["fin"]):
                continue
            salida = min(1.0, (tj["fin"] - t) / 0.12)
            for capa, x, y, aparece, caida in tj["piezas"]:
                if t < aparece:
                    continue
                u = (t - aparece) / dur
                a = min(1.0, u / 0.3) * salida
                pegar(lienzo, capa.con_alfa(a), x, y + rebote(u) * caida)


# ---------- etiqueta de arriba y flechas estilo "Misiones" ----------
class Etiqueta:
    def __init__(self, plan):
        self.piezas = []
        y = 58
        marca = plan.get("marca", "GTA 6")
        if marca:
            f = ImageFont.truetype(letra_o("InterDisplay-Black.otf", "Inter-Black.otf"), 64)
            spr, pad, alto = sprite_texto(marca, f, sombra=0.8)
            self.piezas.append((Capa(spr), (W - f.getlength(marca)) / 2 - pad, y - pad, 0.0))
            y += alto - 2
        texto = (plan.get("etiqueta") or "").upper()
        if texto:
            f = ImageFont.truetype(letra_o("Inter-SemiBold.otf", "Inter-Bold.otf"), 28)
            esp = 5
            ancho = sum(f.getlength(c) for c in texto) + esp * (len(texto) - 1)
            spr, pad, alto = sprite_texto(texto, f, color=(235, 235, 235), espaciado=esp, sombra=0.85)
            self.piezas.append((Capa(spr), (W - ancho) / 2 - pad, y - pad, 0.08))
            y += alto + 6
        if plan.get("spoiler"):
            f = ImageFont.truetype(letra_o("Inter-Bold.otf"), 24)
            spr = sprite_pastilla("SPOILER DE LA HISTORIA", f)
            self.piezas.append((Capa(spr), (W - spr.width) / 2, y - 26, 0.16))

    def dibujar(self, lienzo, t):
        for capa, x, y, aparece in self.piezas:
            if t < aparece:
                continue
            u = (t - aparece) / 0.36
            pegar(lienzo, capa.con_alfa(min(1.0, u / 0.3)), x, y + rebote(u) * 16)


class Flechas:
    def __init__(self, flechas):
        base, self.punta = sprite_flecha()
        self.lista = []
        for f in flechas:
            ang = float(f.get("angulo", 60))  # hacia dónde apunta: 0 derecha, 90 abajo
            rot = base.rotate(-ang, resample=Image.BICUBIC, expand=True)
            cx, cy = base.width / 2, base.height / 2
            px, py = self.punta[0] - cx, self.punta[1] - cy
            r = math.radians(ang)
            tx, ty = px * math.cos(r) - py * math.sin(r), px * math.sin(r) + py * math.cos(r)
            self.lista.append({"capa": Capa(rot), "t": f["t"], "dur": float(f.get("dur", 1.6)),
                               "x": f["x"] * W, "y": f["y"] * H, "off": (rot.width / 2 + tx, rot.height / 2 + ty),
                               "dir": (math.cos(r), math.sin(r))})

    def dibujar(self, lienzo, t):
        for f in self.lista:
            u = t - f["t"]
            if u < 0 or u > f["dur"]:
                continue
            entra = u / 0.38
            dist = rebote(entra) * 150 if entra < 1 else -9 * (0.5 + 0.5 * math.sin(2 * math.pi * 2.2 * (u - 0.38)))
            a = min(1.0, entra / 0.3) * min(1.0, (f["dur"] - u) / 0.2)
            x = f["x"] + f["dir"][0] * dist - f["off"][0]
            y = f["y"] + f["dir"][1] * dist - f["off"][1]
            pegar(lienzo, f["capa"].con_alfa(a), x, y)


# ---------- línea de tiempo ----------
def fuentes_del_plan(plan, carpeta):
    """Lista de crudos: plan["fuentes"] (varios) o plan["fuente"] (uno)."""
    lista = plan.get("fuentes") or [plan["fuente"]]
    out = []
    for f in lista:
        ruta = f if os.path.isabs(f) else os.path.join(carpeta, f)
        w, h = medidas(ruta)
        out.append({"ruta": ruta, "w": w, "h": h, "dur": duracion(ruta), "audio": tiene_audio(ruta)})
    return out


def armar_tramos(plan, fuentes, total):
    rec_ab = float(plan.get("recorte_abajo", 0.15))   # quita subtítulos, avisos y minimapa del juego
    rec_ar = float(plan.get("recorte_arriba", 0.0))
    tramos, t = [], 0.0
    for tr in plan["tramos"]:
        k = int(tr.get("f", 0))
        F = fuentes[k]
        s, e = float(tr["desde"]), min(float(tr["hasta"]), F["dur"])
        v = float(tr.get("vel", 1.0))
        if e - s < 0.1:
            continue
        ch = F["h"] * (1 - rec_ab - rec_ar)
        cw = min(F["w"], ch * W / CAJA_H)
        cx = min(max(float(tr.get("foco", 0.5)) * F["w"] - cw / 2, 0), F["w"] - cw)
        z = tr.get("zoom", [1.0, 1.05])
        if isinstance(z, (int, float)):
            z = [1.0, float(z)]
        tramos.append({"f": k, "s": s, "e": e, "v": v, "ini": t, "d": (e - s) / v, "cw": cw, "ch": ch, "cx": cx,
                       "cy": F["h"] * rec_ar, "z0": float(z[0]), "z1": float(z[1]),
                       "fx": float(tr.get("zoom_x", 0.5)), "fy": float(tr.get("zoom_y", 0.5)),
                       "completo": tr.get("encuadre") == "completo", "mudo": bool(tr.get("mudo"))})
        t += (e - s) / v
    if not tramos:
        raise SystemExit("El plan no tiene tramos válidos.")
    falta = total - t
    if falta > 0:
        ult = tramos[-1]
        extra = falta * ult["v"]
        if ult["e"] + extra <= fuentes[ult["f"]]["dur"] + 1e-3 and falta <= 1.5:
            ult["e"] += extra
            ult["d"] += falta
        else:
            raise SystemExit(f"Faltan {falta:.1f} s de video para cubrir la voz: agrega o alarga tramos.")
    return tramos


def flecha_de_fuente(f, tramos, fuentes):
    """Convierte una flecha marcada en el crudo (crudo, segundo y lugar del cuadro) a la línea final."""
    src = f["fuente"]
    k = int(src.get("f", 0))
    F = fuentes[k]
    for tr in tramos:
        if tr["f"] == k and tr["s"] <= src["t"] <= tr["e"]:
            u = (src["t"] - tr["s"]) / tr["v"]
            px = (src["x"] * F["w"] - tr["cx"]) / tr["cw"] * W
            py = (src["y"] * F["h"] - tr["cy"]) / tr["ch"] * CAJA_H
            z = tr["z0"] + (tr["z1"] - tr["z0"]) * (u / max(tr["d"], 1e-6))
            px = px * z - (W * z - W) * tr["fx"]
            py = py * z - (CAJA_H * z - CAJA_H) * tr["fy"]
            g = dict(f)
            g.update({"t": tr["ini"] + u, "x": px / W, "y": (CAJA_Y + py) / H})
            return g
    print(f"Aviso: la flecha del segundo {src['t']} (crudo {k}) no cae en ningún tramo; se omite.")
    return None


def filtro(plan, tramos, fuentes, total):
    n = len(tramos)
    nf = len(fuentes)
    i_capa, i_voz = nf, nf + 1
    p = []
    for k in range(nf):
        mios = [i for i, tr in enumerate(tramos) if tr["f"] == k]
        if mios:
            p.append(f"[{k}:v]split={len(mios)}" + "".join(f"[v{i}]" for i in mios))
            if fuentes[k]["audio"]:
                p.append(f"[{k}:a]asplit={len(mios)}" + "".join(f"[a{i}]" for i in mios))
    for i, tr in enumerate(tramos):
        cad = f"[v{i}]trim=start={tr['s']:.3f}:end={tr['e']:.3f},setpts=(PTS-STARTPTS)/{tr['v']:.4f}"
        if tr["v"] >= 1.9:
            cad += f",tmix=frames={min(5, int(round(tr['v'])))}"
        cad += f",fps={FPS}"
        if tr["completo"]:
            cad += (f",split[c{i}a][c{i}b];[c{i}b]scale={W}:{CAJA_H}:force_original_aspect_ratio=increase,"
                    f"crop={W}:{CAJA_H},boxblur=20:2,eq=brightness=-0.12[c{i}f];[c{i}a]scale={W}:-2[c{i}m];"
                    f"[c{i}f][c{i}m]overlay=0:(H-h)/2")
        else:
            cw, ch = int(tr["cw"]) // 2 * 2, int(tr["ch"]) // 2 * 2
            cad += f",crop={cw}:{ch}:{int(tr['cx'])}:{int(tr['cy'])},scale={W}:{CAJA_H}:flags=lanczos"
        if abs(tr["z0"] - 1) > 1e-3 or abs(tr["z1"] - 1) > 1e-3:
            z = f"({tr['z0']:.4f}+({tr['z1'] - tr['z0']:.4f})*t/{max(tr['d'], 0.01):.4f})"
            cad += (f",scale=w='trunc({W}*{z}/2)*2':h='trunc({CAJA_H}*{z}/2)*2':eval=frame,"
                    f"crop={W}:{CAJA_H}:(iw-{W})*{tr['fx']:.3f}:(ih-{CAJA_H})*{tr['fy']:.3f}")
        cad += f",setsar=1[s{i}]"
        p.append(cad)
    p.append("".join(f"[s{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[cat]")
    c = plan.get("color", {})
    p.append(f"[cat]eq=contrast={c.get('contraste', 1.08)}:saturation={c.get('saturacion', 1.16)}:"
             f"brightness={c.get('brillo', 0.012)}:gamma={c.get('gamma', 0.98)},"
             f"unsharp=5:5:{c.get('nitidez', 0.45)}:5:5:0[col]")
    p.append("[col]split[m][b]")
    p.append(f"[b]scale=-2:480,crop=270:480,boxblur=12:3,eq=brightness=-0.10:saturation=1.05,scale={W}:{H}[bg]")
    p.append(f"[bg][m]overlay=0:{CAJA_Y}[base]")
    p.append(f"[base][{i_capa}:v]overlay=0:0:format=auto,format=yuv420p,trim=duration={total:.3f}[vout]")

    # audio del juego: bajito, se agacha cuando habla la voz y se calla en lo acelerado
    for i, tr in enumerate(tramos):
        if fuentes[tr["f"]]["audio"]:
            cad = f"[a{i}]atrim=start={tr['s']:.3f}:end={tr['e']:.3f},asetpts=PTS-STARTPTS"
            if abs(tr["v"] - 1) > 1e-3:
                cad += f",atempo={tr['v']:.4f}"
            if tr["v"] > 1.6 or tr["mudo"]:
                cad += ",volume=0"
        else:
            cad = f"aevalsrc=0|0:d={tr['d']:.3f}:s=48000"
        p.append(cad + ",aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo" + f"[g{i}]")
    vj = float(plan.get("audio_juego", 0.12))
    p.append("".join(f"[g{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,volume={vj}[juego]")
    p.append(f"[{i_voz}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,adelay=60|60,"
             f"apad=whole_dur={total:.3f},asplit[vz1][vz2]")
    p.append("[juego][vz1]sidechaincompress=threshold=0.02:ratio=8:attack=10:release=400[jd]")
    p.append(f"[jd][vz2]amix=inputs=2:normalize=0:duration=longest,"
             f"loudnorm=I=-14:TP=-1.5:LRA=11,atrim=duration={total:.3f}[aout]")
    return ";".join(p)


def hoja_revision(video, salida, total):
    cada = 2 if total > 12 else 1
    tw, th = 216, 384
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps=1/{cada},scale={tw}:{th}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, th, tw, 3)
    cols = 10
    filas = (len(fr) + cols - 1) // cols
    hoja = Image.new("RGB", (cols * tw, filas * th))
    d = ImageDraw.Draw(hoja)
    f = ImageFont.truetype(letra_o("Inter-Bold.otf"), 18)
    for i, c in enumerate(fr):
        x, y = (i % cols) * tw, (i // cols) * th
        hoja.paste(Image.fromarray(c), (x, y))
        d.rectangle([x, y, x + 52, y + 24], fill=(0, 0, 0))
        d.text((x + 5, y + 2), f"{i * cada}s", font=f, fill=(255, 230, 0))
    hoja.save(salida, quality=85)


def volumen(video):
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", video, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(m[-1]) if m else None), (float(pk[-1]) if pk else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--prueba", type=float, default=0, help="solo los primeros N segundos")
    a = ap.parse_args()
    c = a.carpeta
    plan = leer_json(os.path.join(c, "plan.json"))
    tiempos = leer_json(os.path.join(c, "tiempos.json"))
    fuentes = fuentes_del_plan(plan, c)
    total = round(tiempos["dur"] + 0.06 + float(plan.get("cola", 0.45)), 3)
    tramos = armar_tramos(plan, fuentes, total)
    if a.prueba:
        total = min(total, a.prueba)

    flechas = []
    for f in plan.get("flechas", []):
        g = flecha_de_fuente(f, tramos, fuentes) if "fuente" in f else f
        if g:
            flechas.append(g)
    capas = [Etiqueta(plan), Flechas(flechas), Tarjetas(tiempos, plan, total)]

    salida = os.path.join(c, "prueba.mp4" if a.prueba else "final.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for F in fuentes:
        cmd += ["-i", F["ruta"]]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-framerate", str(FPS), "-i", "pipe:0",
            "-i", os.path.join(c, "voz.wav"),
            "-filter_complex", filtro(plan, tramos, fuentes, total),
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", str(plan.get("crf", 22)), "-maxrate", "10M",
            "-bufsize", "20M", "-r", str(FPS), "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{total:.3f}", salida]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    vacio = bytes(W * H * 4)
    n = int(math.ceil(total * FPS)) + 2
    try:
        for i in range(n):
            t = i / FPS
            lienzo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for capa in capas:
                capa.dibujar(lienzo, t)
            proc.stdin.write(lienzo.tobytes() if lienzo.getbbox() else vacio)
    except BrokenPipeError:
        pass
    finally:
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
    if proc.wait() != 0:
        raise SystemExit("ffmpeg falló: revisa el mensaje de arriba.")

    hoja_revision(salida, os.path.join(c, "revision.jpg"), total)
    lufs, pico = volumen(salida)
    w, h = medidas(salida)
    print(f"{os.path.basename(salida)}: {duracion(salida):.2f}s · {w}x{h} · {os.path.getsize(salida) / 1e6:.1f} MB · "
          f"volumen {lufs} LUFS · pico {pico} dBFS · revisión: revision.jpg")
    print("tramos: " + ", ".join(f"[{t['f']}] {t['s']:.1f}-{t['e']:.1f}s x{t['v']:g}" for t in tramos))


if __name__ == "__main__":
    main()
