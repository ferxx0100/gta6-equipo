"""Escena «pareja»: diorama low-poly de Vice City con dos personas (recreación propia, no modelos del juego).
Tres bloques flotantes: D0 Vice City al atardecer (calle, playa, edificios art déco, convertible, patrullas) ·
D1 los Cayos (muelle, lancha, tienda militar, mesa de cartas) · D2 gimnasio y cárcel.
Personas facetadas por partes (piernas con rodilla, brazos con codo, cabeza, pelo), sin contorno. +Y = atrás; miran a −Y.

  Blender -b --factory-startup -P escena_pareja.py -- <proyecto> <salida_dir> [--frames a-b] [--escala .5] [--samples 12] [--chequeo 1] [--camcheck 1]
"""
import math, random, sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from toon3d import Kit, clamp, seno, cub, back, rampa, lerp, pop, lin   # noqa: E402
from linea import Linea  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PROY, SAL = Path(argv[0]), Path(argv[1])
OPT = {argv[i][2:]: argv[i + 1] for i in range(2, len(argv) - 1, 2) if argv[i].startswith("--")}
REQ = ["cenar", "policia0", "gta", "leonida", "vice", "jason", "estafa", "ejercito", "cayos", "lucia", "papa", "familia", "carcel",
       "segun", "mejor", "peor", "golpe", "mal", "depender", "osea", "confiar", "protag", "chk", "cierre"]
LN = Linea(PROY); E = LN.eventos(REQ); NF = LN.nf
CIELO = "#F2A27E"
k = Kit(OPT, cielo=CIELO, sol_dir=(-.65, -.7, .55))
sc = k.sc; sc.render.use_freestyle = False
sc.eevee.taa_render_samples = int(OPT.get("samples", 12))
SOL = bpy.data.lights["sol"]; SOL.energy = 2.6; SOL.angle = math.radians(5); SOL.color = (1.0, .86, .72)
WORLD = sc.world.node_tree.nodes["Background"]; WORLD.inputs[1].default_value = 1.0
R = random.Random(31)
OX0, OX1, OX2 = 0.0, 220.0, 440.0


# ------------------------------------------------------------ utilidades (mismo look facetado que la escena «burro»)
def low(nombre, hexc):
    if nombre in k.MATS: return k.MATS[nombre]
    m = bpy.data.materials.new(nombre); m.use_nodes = True; n = m.node_tree.nodes; n.clear()
    out = n.new("ShaderNodeOutputMaterial"); dif = n.new("ShaderNodeBsdfDiffuse"); dif.inputs[0].default_value = (*lin(hexc), 1)
    m.node_tree.links.new(dif.outputs[0], out.inputs[0]); m.diffuse_color = (*lin(hexc), 1); k.MATS[nombre] = m; return m


def brillo(nombre, hexc, fuerza=3.0): return k.plano(nombre, hexc, fuerza)


def obj(nombre, me, mat):
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    return o


def loft(nombre, anillos, mat, lados=8, jit=.02, parent=None):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); filas = []; pts = [Vector(a[:3]) for a in anillos]; rj = random.Random(hash(nombre) & 0xffff)
    for i, a in enumerate(anillos):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); u = Vector((0, 1, 0)) if abs(t.y) < .9 else Vector((1, 0, 0))
        v = t.cross(u).normalized(); u = v.cross(t).normalized(); ry, rz = a[3], a[4]; fila = []
        for j in range(lados):
            an = 2 * math.pi * (j + .5 * (i % 2)) / lados; jj = 1 + rj.uniform(-jit, jit) * (0 < i < len(anillos) - 1)
            fila.append(bm.verts.new(pts[i] + u * (ry * jj * math.cos(an)) + v * (rz * jj * math.sin(an))))
        filas.append(fila)
    for A, B in zip(filas, filas[1:]):
        for j in range(lados):
            j2 = (j + 1) % lados
            try: bm.faces.new((A[j], A[j2], B[j2], B[j]))
            except ValueError: pass
    bm.faces.new(list(reversed(filas[0]))); bm.faces.new(filas[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = obj(nombre, me, mat); o.parent = parent; return o


def bola(nombre, r, mat, esc=(1, 1, 1), sub=1, loc=(0, 0, 0), parent=None, jit=.06):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); rj = random.Random(hash(nombre) & 0xffff)
    for v in bm.verts: v.co *= 1 + rj.uniform(-jit, jit)
    bm.to_mesh(me); bm.free(); o = obj(nombre, me, mat); o.scale = esc; o.location = loc; o.parent = parent; return o


def cono(nombre, r1, r2, h, lados, mat, loc=(0, 0, 0), parent=None):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=lados, radius1=r1, radius2=r2, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts); bm.to_mesh(me); bm.free(); o = obj(nombre, me, mat); o.location = loc; o.parent = parent; return o


def caja(nombre, x0, y0, z0, x1, y1, z1, mat, bisel=True):
    return k.caja(nombre, x0, y0, z0, x1, y1, z1, mat, linea=True, bisel=bisel)


def cajap(nombre, c, d, mat, parent, bisel=True):
    """Caja con centro c y medidas d, hija de `parent` (coordenadas locales)."""
    o = k.caja(nombre, -d[0] / 2, -d[1] / 2, -d[2] / 2, d[0] / 2, d[1] / 2, d[2] / 2, mat, linea=True, bisel=bisel); o.parent = parent; o.location = c; return o


def vacio(nombre, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(nombre, None); sc.collection.objects.link(e); e.location = loc; e.parent = parent; e.rotation_mode = 'XYZ'; return e


def ver(o, v):
    for q in [o] + list(o.children_recursive): q.hide_render = not v; q.hide_viewport = not v


def facetar(o):
    for p in o.data.polygons: p.use_smooth = False


# ------------------------------------------------------------ personas (recreación propia, facetada)
ROPA = dict(
    jason=dict(piel="#C8906A", pelo="#2B1E16", top="#5E6A73", pant="#33435E", zap="#E9E4DA", tipo="corto", barba=True, s=1.0),
    lucia=dict(piel="#B9805C", pelo="#1A1412", top="#E0667A", pant="#232A3A", zap="#F2EDE4", tipo="cola", barba=False, s=.94),
    papa=dict(piel="#B07A55", pelo="#8C8880", top="#6E5A48", pant="#3C3A36", zap="#2A2622", tipo="corto", barba=True, s=1.02),
    mama=dict(piel="#B9805C", pelo="#2A1E1A", top="#5E8C6A", pant="#3A3440", zap="#2A2622", tipo="chongo", barba=False, s=.92),
    hermano=dict(piel="#B9805C", pelo="#1A1412", top="#F0C24B", pant="#3A4A6A", zap="#F2EDE4", tipo="corto", barba=False, s=.7),
    turbio1=dict(piel="#D8A882", pelo="#5A3A22", top="#4A4A52", pant="#2E2E34", zap="#1E1E22", tipo="gorra", barba=True, s=1.0),
    turbio2=dict(piel="#9C6A48", pelo="#141010", top="#7A2E3A", pant="#2E2E34", zap="#1E1E22", tipo="corto", barba=False, s=.98),
)
MILITAR = "#5E6B3A"; MILITAR2 = "#4C5730"; NARANJA = "#E8792A"; TIRANTES = "#F2F0EA"


def persona(nm, clave):
    P = ROPA[clave]; s = P["s"]
    mp, mpe, mt, mpa, mz = low(f"{nm}_piel", P["piel"]), low(f"{nm}_pelo", P["pelo"]), low(f"{nm}_top", P["top"]), low(f"{nm}_pant", P["pant"]), low(f"{nm}_zap", P["zap"])
    root = vacio(nm); root.scale = (s, s, s); mujer = P["tipo"] in ("cola", "chongo")
    hw = .1 if mujer else .11; sw = .19 if mujer else .22
    # cadera y torso
    pel = loft(f"{nm}_pelvis", [(0, 0, .84, .11, .15 if mujer else .16), (0, 0, .96, .12, .17), (0, 0, 1.04, .11, .15)], mpa, 8, .02, root)
    tor = loft(f"{nm}_torso", [(0, 0, 1.0, .115, .155), (0, 0, 1.16, .12, .15 if mujer else .16), (0, .0, 1.34, .135, .19 if mujer else .21),
                               (0, 0, 1.44, .12, .19 if mujer else .22), (0, 0, 1.5, .06, .09)], mt, 8, .02, root)
    cue = loft(f"{nm}_cuello", [(0, 0, 1.46, .05, .05), (0, 0, 1.6, .045, .045)], mp, 6, .01, root)
    cab = vacio(f"{nm}_cab", (0, 0, 1.6), root)
    bola(f"{nm}_cabeza", .108, mp, (.92, 1.0, 1.18), 2, (0, -.01, .1), cab, .03)
    bola(f"{nm}_nariz", .022, mp, (1, 1.3, 1.1), 1, (0, -.115, .09), cab, 0)
    mo = low("ojo", "#151210")
    for sg in (1, -1):
        bola(f"{nm}_ojo{sg}", .014, mo, (1, .6, 1), 1, (sg * .04, -.1, .125), cab, 0)
        bola(f"{nm}_ceja{sg}", .02, mpe, (1.6, .5, .4), 1, (sg * .042, -.098, .155), cab, 0)
        bola(f"{nm}_oreja{sg}", .025, mp, (.5, 1, 1.3), 1, (sg * .1, 0, .1), cab, 0)
    t = P["tipo"]
    if t in ("corto", "gorra"):
        bola(f"{nm}_pelo", .114, mpe, (.95, 1.04, .72), 2, (0, .012, .165), cab, .04)
        if t == "gorra":
            bola(f"{nm}_gorra", .118, low("gorra", "#2C3E50"), (.98, 1.05, .6), 2, (0, .005, .19), cab, .02)
            cajap(f"{nm}_visera", (0, -.12, .19), (.16, .1, .015), low("gorra", "#2C3E50"), cab, False)
    else:
        bola(f"{nm}_pelo", .118, mpe, (.98, 1.06, .8), 2, (0, .02, .16), cab, .04)
        for sg in (1, -1): loft(f"{nm}_mecha{sg}", [(sg * .085, -.01, .19, .03, .03), (sg * .1, .02, .07, .035, .03), (sg * .095, .03, -.03, .02, .02)], mpe, 6, .02, cab)
        if t == "cola": loft(f"{nm}_cola", [(0, .1, .2, .04, .04), (0, .17, .1, .055, .05), (0, .2, -.08, .045, .04), (0, .19, -.2, .01, .01)], mpe, 7, .03, cab)
        else: bola(f"{nm}_chongo", .06, mpe, (1, 1, .9), 1, (0, .1, .25), cab, .05)
    if P["barba"]:
        loft(f"{nm}_barba", [(-.085, -.02, .06, .035, .03), (-.06, -.07, .015, .04, .03), (0, -.095, -.005, .045, .035), (.06, -.07, .015, .04, .03), (.085, -.02, .06, .035, .03)], mpe, 6, .02, cab)
    # piernas: cadera → rodilla → zapato
    PI = {}
    for sg in (1, -1):
        hip = vacio(f"{nm}_ph{sg}", (sg * hw, 0, .935), root)
        loft(f"{nm}_muslo{sg}", [(0, 0, .04, .085, .085), (0, 0, -.42, .065, .065)], mpa, 7, .02, hip)
        kn = vacio(f"{nm}_pk{sg}", (0, 0, -.43), hip)
        loft(f"{nm}_espin{sg}", [(0, 0, .03, .063, .063), (0, 0, -.4, .05, .05)], mpa, 7, .02, kn)
        loft(f"{nm}_zapato{sg}", [(0, .03, -.405, .055, .05), (0, -.06, -.44, .05, .06), (0, -.13, -.45, .03, .045)], mz, 6, .02, kn)
        PI[sg] = (hip, kn)
    # brazos: hombro → codo → mano
    BR = {}
    for sg in (1, -1):
        sh = vacio(f"{nm}_bh{sg}", (sg * sw, 0, 1.4), root)
        loft(f"{nm}_manga{sg}", [(0, 0, .04, .06, .06), (0, 0, -.15, .055, .055)], mt, 7, .02, sh)
        loft(f"{nm}_brazo{sg}", [(0, 0, -.12, .047, .047), (0, 0, -.29, .042, .042)], mp, 7, .02, sh)
        el = vacio(f"{nm}_bc{sg}", (0, 0, -.29), sh)
        loft(f"{nm}_antebr{sg}", [(0, 0, .02, .04, .04), (0, 0, -.24, .033, .033)], mp, 7, .02, el)
        bola(f"{nm}_mano{sg}", .045, mp, (.8, .6, 1.1), 1, (0, 0, -.28), el, .03)
        BR[sg] = (sh, el)
    return dict(root=root, nm=nm, cab=cab, pi=PI, br=BR, s=s, top=tor, mt=mt, mpa=mpa, pel=pel,
                mangas=[bpy.data.objects[f"{nm}_manga{sg}"] for sg in (1, -1)],
                piernas=[bpy.data.objects[f"{nm}_{p}{sg}"] for p in ("muslo", "espin") for sg in (1, -1)])


def vestir(A, top=None, pant=None, manga_piel=False):
    """Cambia la ropa por cuadro: top/pant = material o None (el original)."""
    mt = top or A["mt"]; mp = pant or A["mpa"]
    A["top"].data.materials[0] = mt
    for o in A["mangas"]: o.data.materials[0] = (bpy.data.materials[f"{A['nm']}_piel"] if manga_piel else mt)
    A["pel"].data.materials[0] = mp
    for o in A["piernas"]: o.data.materials[0] = mp


def pose(A, x, y, rumbo=0.0, fase=0.0, amp=0.0, brazos=None, cab=(0, 0), z=None, abre=.12):
    """rumbo 0 = mira a −Y (a cámara de frente). brazos = {sg: (adelante, afuera, codo)} para poses (pelear, saludo…)."""
    if z is None: z = .05 if (OX2 - 6 <= x <= OX2 - .6 and -2.4 <= y <= 2.8) else 0.0     # sobre el tapete del gimnasio
    A["root"].location = (x, y, z); A["root"].rotation_euler = (0, 0, rumbo)
    for sg, (hip, kn) in A["pi"].items():
        ph = fase + (0 if sg == 1 else math.pi); s = math.sin(ph)
        hip.rotation_euler = (-amp * s, 0, 0); kn.rotation_euler = (max(0, amp * 1.3 * math.sin(ph - 1.2)), 0, 0)
    for sg, (sh, el) in A["br"].items():
        if brazos and sg in brazos:
            ad, af, co = brazos[sg]; sh.rotation_euler = (-ad, -sg * af, 0); el.rotation_euler = (-co, 0, 0)
        else:
            ph = fase + (math.pi if sg == 1 else 0); sh.rotation_euler = (-amp * .8 * math.sin(ph), -sg * abre, 0); el.rotation_euler = (-.25 - amp * .4, 0, 0)
    A["cab"].rotation_euler = (cab[1], 0, cab[0])


def ruta(pts, f0, f1, f):
    u = seno(rampa(f, f0, f1 - f0)); L = [(Vector(a) - Vector(b)).length for a, b in zip(pts[1:], pts)]; tot = sum(L); d = u * tot; ac = 0; i = 0
    while i < len(L) - 1 and ac + L[i] < d: ac += L[i]; i += 1
    a, b = Vector(pts[i]), Vector(pts[i + 1]); t = (d - ac) / L[i] if L[i] else 0; p = a.lerp(b, t)
    r = math.atan2(b.x - a.x, -(b.y - a.y)); return p.x, p.y, r, (f0 <= f < f1)


# ------------------------------------------------------------ escenario
def bloque(nm, ox, arriba, S=7.0):
    cols = (arriba, "#C49C63", "#8E6A45", "#6E6256")
    for i, (c, z1, z0) in enumerate(zip(cols, (0, -.25, -.8, -1.35), (-.25, -.8, -1.35, -1.9))):
        caja(f"sl_{nm}{i}", ox - S, -S, z0, ox + S, S, z1, low(f"tierra_{nm}{i}", c), bisel=False)


def palmera(nm, x, y, s=1.0, inclina=.25):
    mt, mh, mh2 = low("palma_t", "#8A6A48"), low("palma_h", "#3F8F4A"), low("palma_h2", "#2F7A40")
    pts = [(x + inclina * s * (i / 6) ** 1.6 * 2.2, y, 4.6 * s * i / 6, (.16 - .06 * i / 6) * s, (.16 - .06 * i / 6) * s) for i in range(7)]
    loft(f"pr_palma_{nm}t", pts, mt, 7, .03); tx, ty, tz = pts[-1][0], y, pts[-1][2]
    for j in range(8):
        a = 2 * math.pi * j / 8 + .2; L = (1.5 + .3 * (j % 2)) * s; c, sn = math.cos(a), math.sin(a)
        loft(f"pr_palma_{nm}h{j}", [(tx, ty, tz, .05 * s, .05 * s), (tx + c * L * .5, ty + sn * L * .5, tz + .35 * s, .07 * s, .26 * s), (tx + c * L, ty + sn * L, tz - .25 * s, .02 * s, .06 * s)],
             mh if j % 2 else mh2, 4, .02)
    bola(f"pr_palma_{nm}coco", .16 * s, low("coco", "#6B4A2A"), (1, 1, 1), 1, (tx + .1, ty - .12, tz - .12), None, .05)


def edificio(nm, x0, x1, y0, y1, h, color, banda, neon):
    mc, mb, mv = low(f"ed_{nm}", color), low(f"edb_{nm}", banda), low("vidrio_ed", "#3D4A6B")
    caja(f"pr_ed_{nm}", x0, y0, 0, x1, y1, h, mc)
    for z in [1.2 + 1.25 * i for i in range(int((h - 1) / 1.25))]:
        caja(f"pr_edv_{nm}{z:.1f}", x0 + .25, y0 - .04, z, x1 - .25, y0 + .02, z + .55, mv)
        caja(f"pr_edb_{nm}{z:.1f}", x0 - .04, y0 - .08, z + .75, x1 + .04, y1 + .04, z + .85, mb)
    caja(f"pr_edt_{nm}", x0 + (x1 - x0) * .3, y0 + .2, h, x1 - (x1 - x0) * .3, y1 - .2, h + .7, mb)
    caja(f"pr_edn_{nm}", x0 - .02, y0 - .1, h - .25, x1 + .02, y0 - .04, h - .15, brillo(f"neon_{nm}", neon, 4.0), bisel=False)


def auto(nm, color, policia=False):
    root = vacio(nm); mc = low(f"{nm}_c", color); mn = low("llanta", "#1C1C20"); mr = low("rin", "#C9CED6"); mv = low("parab", "#9FD3E6"); mi = low("interior", "#5A3A2E")
    cajap(f"{nm}_bajo", (0, 0, .5), (3.9, 1.7, .5), mc, root)
    cajap(f"{nm}_cofre", (1.25, 0, .8), (1.4, 1.6, .14), mc, root); cajap(f"{nm}_cajuela", (-1.4, 0, .8), (1.1, 1.6, .14), mc, root)
    if policia:
        cajap(f"{nm}_cabina", (-.15, 0, 1.08), (1.9, 1.5, .62), low("pol_n", "#1D2130"), root)
        cajap(f"{nm}_puerta", (-.15, 0, .55), (1.9, 1.74, .36), low("pol_b", "#F4F4F2"), root)
        LUZ = [cajap(f"{nm}_luzR", (-.15, .32, 1.45), (.36, .5, .14), brillo(f"{nm}_r", "#FF2A3A", 5), root, False),
               cajap(f"{nm}_luzA", (-.15, -.32, 1.45), (.36, .5, .14), brillo(f"{nm}_a", "#2A6BFF", 5), root, False)]
    else:
        cajap(f"{nm}_parab", (.42, 0, 1.05), (.08, 1.5, .42), mv, root); cajap(f"{nm}_asiento", (-.35, 0, .9), (.9, 1.4, .3), mi, root); LUZ = []
        cajap(f"{nm}_resp", (-.72, 0, 1.12), (.18, 1.4, .36), mi, root)
    for sx in (1.25, -1.25):
        for sy in (.86, -.86):
            l_ = k.cil(f"{nm}_ll{sx}{sy}", 0, 0, 0, .36, .26, mn, seg=10, eje="y"); facetar(l_); l_.parent = root; l_.location = (sx, sy, .36)
            r_ = k.cil(f"{nm}_ri{sx}{sy}", 0, 0, 0, .2, .02, mr, seg=8, eje="y"); facetar(r_); r_.parent = root; r_.location = (sx, sy + (.135 if sy > 0 else -.135), .36)
    for sy in (.55, -.55):
        cajap(f"{nm}_faro{sy}", (1.96, sy, .6), (.04, .3, .14), brillo("faro", "#FFF3C4", 2.5), root, False)
    return dict(root=root, luz=LUZ)


def nube_sol():
    bola("sol_disco", 9, brillo("sol_d", "#FFD07A", 2.2), (1, .2, 1), 2, (OX0 + 18, 95, 8), None, 0)
    for j, (dx, z, s) in enumerate(((-30, 24, 1), (6, 30, .8), (34, 20, 1.2), (-52, 18, .9))):
        for q, (u, v, r) in enumerate(((0, 0, 4), (4, .6, 3), (-3.6, .4, 2.6))):
            bola(f"nube_{j}{q}", r * s, low("nube_b", "#FFE1CF"), (1, .5, .5), 1, (OX0 + dx + u * s, 80, z + v * s), None, .05)


def skyline(ox, tono="#7A5A93"):
    m, m2, mv = low("sky1", tono), low("sky2", "#694C82"), brillo("skyv", "#FFE6A3", 1.6)
    r_ = random.Random(int(ox) + 7)
    for j in range(22):
        x = ox - 60 + j * 5.7 + r_.uniform(-1, 1); h = r_.uniform(6, 22); w = r_.uniform(2.5, 4.5); y = r_.uniform(48, 58)
        caja(f"sky_{int(ox)}_{j}", x - w / 2, y, -12, x + w / 2, y + 3, h, m if j % 2 else m2, bisel=False)
        for q in range(int(h / 3)):
            if r_.random() < .55: caja(f"skyv_{int(ox)}_{j}_{q}", x - w / 2 + .5, y - .05, 1 + q * 3, x + w / 2 - .5, y + .05, 1.6 + q * 3, mv, bisel=False)


# ------------------------------------------------------------ D0 · Vice City
bloque("D0", OX0, "#E9D3A1")
caja("pr_mar", OX0 - 7, -7, -.02, OX0 + 7, -5.4, .03, brillo("mar", "#3FB8C9", .9), bisel=False)
caja("pr_espuma", OX0 - 7, -5.5, -.01, OX0 + 7, -5.25, .04, brillo("espuma", "#F3FBF8", 1.1), bisel=False)
caja("pr_calle", OX0 - 7, -.4, 0, OX0 + 7, 2.6, .03, low("asfalto", "#3B3A45"), bisel=False)
for i in range(7): caja(f"pr_raya{i}", OX0 - 6.5 + i * 2, 1.05, .03, OX0 - 5.7 + i * 2, 1.15, .045, low("raya", "#F2C94C"), bisel=False)
caja("pr_banq", OX0 - 7, 2.6, 0, OX0 + 7, 3.6, .14, low("banqueta", "#D9CFC2"), bisel=False)
edificio("a", OX0 - 6.8, OX0 - 2.4, 3.8, 6.8, 6.2, "#F6B7C6", "#F4F1EA", "#FF5FA8")
edificio("b", OX0 - 2.0, OX0 + 2.0, 3.8, 6.8, 8.0, "#9FE3D6", "#F4F1EA", "#40E0F0")
edificio("c", OX0 + 2.4, OX0 + 6.8, 3.8, 6.8, 5.4, "#F8E1A0", "#F4F1EA", "#FF8C3A")
palmera("p0", OX0 - 5.6, -3.4, 1.05, .3); palmera("p1", OX0 + 5.4, -3.9, .95, -.3); palmera("p2", OX0 - 4.4, 3.2, .9, .2); palmera("p3", OX0 + 4.6, 3.15, .85, -.2)
for j, (x, y) in enumerate(((-2.6, -4.6), (2.2, -4.4))):
    caja(f"pr_toalla{j}", OX0 + x - .45, y - .9, 0, OX0 + x + .45, y + .9, .03, low(f"toalla{j}", ("#4FB6E0", "#F2667E")[j]), bisel=False)
cono("pr_somb_p", .04, .04, 2.0, 6, low("poste_s", "#EDE7DA"), (OX0 + 3.6, -4.6, 0)); cono("pr_somb", 1.2, .05, .5, 8, low("sombrilla", "#F2667E"), (OX0 + 3.6, -4.6, 1.75))
nube_sol(); skyline(OX0)
JAS = persona("JA", "jason"); LUC = persona("LU", "lucia")
CAR = auto("CR", "#F4F1EA"); POL1 = auto("PA", "#F4F4F2", True); POL2 = auto("PB", "#F4F4F2", True)
# mesa de la cena (aparece en «cenar»)
MESA = vacio("pr_mesa"); MESA.location = (OX0, -2.4, 0)
k.cil("pr_mesa_t", 0, 0, .74, .45, .05, low("mantel", "#F7F3EA"), seg=12).parent = MESA
k.cil("pr_mesa_p", 0, 0, .37, .05, .72, low("metal", "#3A3A40"), seg=8).parent = MESA
k.cil("pr_mesa_v", 0, 0, .86, .03, .18, low("vela", "#F4E9C8"), seg=6).parent = MESA
bola("pr_mesa_f", .03, brillo("flama", "#FFC24A", 6), (1, 1, 1.6), 1, (0, 0, .99), MESA, 0)
for o in MESA.children:
    if o.type == 'MESH': facetar(o)

# ------------------------------------------------------------ D1 · los Cayos (Jason)
bloque("D1", OX1, "#CDB27A")
caja("pr_mar1", OX1 - 7, -7, -.02, OX1 + 7, -2.6, .03, brillo("mar", "#3FB8C9", .9), bisel=False)
for i in range(9): caja(f"pr_muelle{i}", OX1 - 1.2, -2.7 - i * .48, .25, OX1 + 1.2, -2.32 - i * .48, .35, low("madera", "#9A6E45"))
for sx in (-1.1, 1.1):
    for j in range(3): k.cil(f"pr_mpos{sx}{j}", OX1 + sx, -3.2 - j * 1.6, .1, .09, .5, low("madera2", "#7A5534"), seg=6)
LANCHA = vacio("pr_lancha"); LANCHA.location = (OX1 + 2.6, -4.6, 0)
loft("pr_lancha_c", [(0, 2.0, .2, .05, .05), (0, 1.4, .3, .55, .32), (0, -.4, .3, .7, .36), (0, -1.6, .3, .62, .34)], low("lancha", "#F4F1EA"), 8, .01, LANCHA)
cajap("pr_lancha_b", (0, -.2, .55), (1.0, 1.6, .12), low("lancha_b", "#2E7FB8"), LANCHA)
cajap("pr_lancha_v", (0, .5, .85), (.9, .08, .45), low("parab", "#9FD3E6"), LANCHA)
TIENDA = vacio("pr_tienda"); TIENDA.location = (OX1 - 3.6, 3.2, 0)
cono("pr_tienda_c", 1.9, .05, 2.2, 4, low("lona", MILITAR), (0, 0, 0), TIENDA).rotation_euler = (0, 0, math.pi / 4)
cajap("pr_tienda_p", (0, -1.32, .7), (.8, .05, 1.3), low("lona2", MILITAR2), TIENDA, False)
for j in range(3): cajap(f"pr_caja_m{j}", (1.9 + .1 * j, .2 - .7 * j, .25 + (j == 1) * .0), (.6, .6, .5), low("caja_m", "#6A6A3A"), TIENDA)
MESA1 = vacio("pr_cartas"); MESA1.location = (OX1 + 3.4, 2.2, 0)
cajap("pr_cartas_t", (0, 0, .75), (1.4, .9, .06), low("fieltro", "#2F7A4A"), MESA1); cajap("pr_cartas_p", (0, 0, .37), (.12, .12, .72), low("metal", "#3A3A40"), MESA1)
for j in range(5): cajap(f"pr_carta{j}", (-.4 + .2 * j, -.1, .79), (.12, .17, .01), low("carta", "#F7F3EA"), MESA1, False)
for j in range(3): k.cil(f"pr_ficha{j}", .45, .2, .8 + .02 * j, .05, .02, low("ficha", "#D63A3A"), seg=8).parent = MESA1
palmera("p10", OX1 - 5.5, -1.5, .95, .3); palmera("p11", OX1 + 5.6, -.5, 1.0, -.25); palmera("p12", OX1 + .8, 5.6, .85, .2)
skyline(OX1, "#7E6198")
JA1 = persona("J1", "jason"); T1 = persona("T1", "turbio1"); T2 = persona("T2", "turbio2")

# ------------------------------------------------------------ D2 · gimnasio y cárcel (Lucia)
bloque("D2", OX2, "#C9C1B2")
caja("pr_tapete", OX2 - 6, -2.4, 0, OX2 - .6, 2.8, .05, low("tapete", "#2E5E8C"), bisel=False)
SACO = vacio("pr_saco"); SACO.location = (OX2 - 3.2, .9, 0)
cajap("pr_saco_v", (0, 0, 2.6), (1.6, .14, .14), low("metal", "#3A3A40"), SACO); cajap("pr_saco_pa", (-.75, 0, 1.3), (.12, .12, 2.6), low("metal", "#3A3A40"), SACO)
cajap("pr_saco_pb", (.75, 0, 1.3), (.12, .12, 2.6), low("metal", "#3A3A40"), SACO)
SACO_B = vacio("pr_saco_bp", (0, 0, 2.55), SACO)
loft("pr_saco_s", [(0, 0, -.35, .2, .2), (0, 0, -.6, .26, .26), (0, 0, -1.4, .26, .26), (0, 0, -1.55, .18, .18)], low("saco", "#B8323C"), 9, .02, SACO_B)
k.cil("pr_saco_c", 0, 0, -.18, .015, .36, low("metal", "#3A3A40"), seg=6).parent = SACO_B
MURO = [caja("pr_muro", OX2 + .8, 3.6, 0, OX2 + 6.8, 4.3, 4.2, low("muro", "#A9A49A"))]
MURO += [caja(f"pr_muro_l{j}", OX2 + .8, 3.55, .7 + j * 1.1, OX2 + 6.8, 3.6, .78 + j * 1.1, low("muro2", "#8E897F"), bisel=False) for j in range(3)]
TORRE = vacio("pr_torre"); TORRE.location = (OX2 + 6.0, 2.6, 0)
for sx in (-.5, .5):
    for sy in (-.5, .5): cajap(f"pr_torre_p{sx}{sy}", (sx, sy, 2.2), (.12, .12, 4.4), low("metal2", "#5A5E66"), TORRE)
cajap("pr_torre_c", (0, 0, 4.7), (1.5, 1.5, .9), low("muro", "#A9A49A"), TORRE); cono("pr_torre_t", 1.15, .05, .6, 4, low("techo_t", "#4A4E56"), (0, 0, 5.15), TORRE).rotation_euler = (0, 0, math.pi / 4)
cajap("pr_torre_l", (0, -.76, 4.75), (.9, .03, .3), brillo("torre_luz", "#FFE9A0", 2), TORRE, False)
REJA = []
for j in range(23):
    b_ = k.cil(f"pr_reja{j}", OX2 + 1.0 + j * .26, -1.6, 1.3, .03, 2.6, low("metal2", "#5A5E66"), seg=6); facetar(b_); REJA.append(b_)
REJA += [caja(f"pr_rejah{z}", OX2 + .9, -1.66, z, OX2 + 6.8, -1.54, z + .09, low("metal2", "#5A5E66")) for z in (.15, 2.5)]
for j in range(10): cono(f"pr_puas{j}", .06, .005, .18, 4, low("metal2", "#5A5E66"), (OX2 + 1.1 + j * .6, -1.6, 2.59))
palmera("p20", OX2 - 5.6, -4.8, .9, .3); palmera("p21", OX2 + 5.8, -5.2, .9, -.3)
skyline(OX2, "#7E6198")
LU2 = persona("L2", "lucia"); PAPA = persona("PP", "papa"); MAMA = persona("MM", "mama"); HER = persona("HH", "hermano")
M_MIL, M_MIL2, M_NAR, M_TIR = low("ropa_mil", MILITAR), low("ropa_mil2", MILITAR2), low("ropa_nar", NARANJA), low("ropa_tir", TIRANTES)
GUANTE = [bola(f"L2_guante{sg}", .065, low("guante", "#C62A35"), (1, 1, 1), 1, (0, 0, -.27), bpy.data.objects[f"L2_bc{sg}"], .03) for sg in (1, -1)]
PAD = bola("PP_pad", .1, low("pad", "#2A2A30"), (1, .6, 1.2), 1, (0, -.05, -.3), bpy.data.objects["PP_bc1"], .03)


# ------------------------------------------------------------ cámara por tomas (corte seco)
def W(n): return E[n]


TOMAS = []
def toma(f0, f1, mira, az, el, d30, lente=60, mira2=None, az2=None, el2=None, d2=None):
    TOMAS.append(dict(f0=int(f0), f1=int(f1), m=Vector(mira), az=az, el=el, d=d30, l=lente, m2=Vector(mira2 or mira), az2=az if az2 is None else az2,
                      el2=el if el2 is None else el2, d2=d30 if d2 is None else d2))


PAR = Vector((OX0, -1.9, 1.45))
toma(0, W("cenar"), PAR, -6, 6, 6.2, d2=5.0)
toma(W("cenar"), W("policia0"), (OX0, -2.3, 1.0), 28, 18, 7.5, az2=22, d2=6.8)
toma(W("policia0"), W("gta"), (OX0 + 1.2, -.6, 1.1), -18, 12, 11, d2=10)
toma(W("gta"), W("leonida"), (OX0, 0, 1.2), 12, 32, 24, az2=18, d2=22)
toma(W("leonida"), W("vice"), (OX0, 1, 2.5), -14, 40, 30, az2=-8, d2=28)
toma(W("vice"), W("jason"), (OX0, 3, 4.5), 4, 8, 20, d2=18)
J1C = Vector((OX1 + 3.4, 1.25, 1.62))
toma(W("jason"), W("estafa"), (OX1, -.6, 1.65), -4, 4, 3.0, d2=2.6)
toma(W("estafa"), W("ejercito"), (OX1 + 3.4, 1.6, 1.0), -22, 18, 9.5, az2=-16, d2=8.8)
toma(W("ejercito"), W("cayos"), (OX1 - 2.9, 1.2, 1.1), 22, 12, 8.5, d2=7.6)
toma(W("cayos"), W("lucia"), (OX1 + .8, -4.2, .9), -28, 16, 12, az2=-22, d2=11)
toma(W("lucia"), W("papa"), (OX2 - 3.2, -1.9, 1.55), 6, 4, 2.9, d2=2.5)
toma(W("papa"), W("familia"), (OX2 - 3.5, .4, 1.2), -78, 10, 8.5, az2=-72, d2=7.8)
toma(W("familia"), W("carcel"), (OX2 - 2.4, .1, 1.0), 14, 10, 9.5, d2=8.8)
toma(W("carcel"), W("segun"), (OX2 + 3.6, .2, 1.1), -8, 8, 7.5, d2=6.4)
toma(W("segun"), W("mejor"), PAR, 2, 5, 4.6, d2=4.0)
toma(W("mejor"), W("peor"), PAR + Vector((-.32, 0, .25)), -18, 4, 2.6, d2=2.3)
toma(W("peor"), W("golpe"), PAR + Vector((.34, 0, .25)), 18, 4, 2.6, d2=2.3)
toma(W("golpe"), W("mal"), (OX0, .1, 1.0), -30, 18, 11, az2=-24, d2=10)
toma(W("mal"), W("depender"), (OX0, .3, 1.0), 10, 34, 20, az2=16, d2=19)
toma(W("depender"), W("osea"), (OX0, -1.0, 1.2), 0, -4, 7.5, d2=6.6)
toma(W("osea"), W("confiar"), PAR, 0, 5, 9.0, d2=3.6)
toma(W("confiar"), W("protag"), PAR, -24, 6, 5.0, az2=-30, d2=4.6)
toma(W("protag"), W("chk"), PAR + Vector((0, 0, .2)), 0, 3, 3.3, d2=2.9)
toma(W("chk"), W("cierre"), (OX0, 0, .6), 6, 52, 30, az2=14, d2=31)
toma(W("cierre"), NF + 1, (OX0, -.8, 1.6), -8, 8, 10, az2=-2, d2=16)


def camara(f):
    t = next((q for q in TOMAS if q["f0"] <= f < q["f1"]), TOMAS[-1])
    if t["f0"] == W("osea"): u = cub(rampa(f, t["f0"], 9))                      # zoom dramático de la broma
    else: u = seno(rampa(f, t["f0"], t["f1"] - t["f0"]))
    m = t["m"].lerp(t["m2"], u); az = lerp(t["az"], t["az2"], u); el = lerp(t["el"], t["el2"], u); d30 = lerp(t["d"], t["d2"], u); lente = t["l"]
    d = d30 * lente / 30; a, e = math.radians(az), math.radians(el)
    sac = Vector((math.sin(f * 1.9), 0, math.cos(f * 2.3))) * .025 * (W("mal") <= f < W("mal") + 10)
    k.cam.location = m + d * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) + sac
    k.cam.rotation_euler = (m - k.cam.location).to_track_quat('-Z', 'Y').to_euler(); k.cam_d.lens = lente


# ------------------------------------------------------------ actualizar (función pura del cuadro)
FR = lambda f: f * .36


def luces(P, f, on):
    for j, o in enumerate(P["luz"]):
        prendida = on and (int(f / 4) + j) % 2 == 0
        o.data.materials[0].node_tree.nodes["Emission"].inputs[1].default_value = 7.0 if prendida else .25


def update(f):
    camara(f)
    resp = .01 * math.sin(f * .09)
    # ---- D0
    poli = W("policia0") <= f < W("gta") or W("mal") <= f < W("chk")
    ver(MESA, W("cenar") <= f < W("gta")); MESA.scale = (max(pop(f, W("cenar"), 10), .001),) * 3
    if f < W("gta"):
        pose(JAS, OX0 + .38, -2.0 if f < W("cenar") else -1.6, .12, brazos={-1: (.15, .35, .6)}, cab=(.25 * seno(rampa(f, W("policia0"), 8)), 0))
        pose(LUC, OX0 - .38, -2.0 if f < W("cenar") else -1.6, -.12, brazos={1: (.15, .35, .6)}, cab=(.3 * seno(rampa(f, W("policia0"), 8)), 0))
        if W("cenar") <= f:
            pose(JAS, OX0 + .7, -2.4, -1.4, cab=(.3 * seno(rampa(f, W("policia0"), 8)), 0), brazos={1: (.9, .1, 1.2), -1: (.9, .1, 1.2)})
            pose(LUC, OX0 - .7, -2.4, 1.4, cab=(-.3 * seno(rampa(f, W("policia0"), 8)), 0), brazos={1: (.9, .1, 1.2), -1: (.9, .1, 1.2)})
    elif f < W("golpe"):
        pose(JAS, OX0 + .36, -1.9, .1 + resp, brazos={-1: (.1, .3, .4)}); pose(LUC, OX0 - .36, -1.9, -.1, brazos={1: (.1, .3, .4)})
        if f >= W("segun"):
            pose(JAS, OX0 + .4, -1.9, -.35, cab=(-.25, 0)); pose(LUC, OX0 - .4, -1.9, .35, cab=(.25, 0))
    elif f < W("depender"):
        u = rampa(f, W("golpe"), 30)          # salen del auto y voltean a las patrullas
        pose(JAS, OX0 + .45, -1.6, lerp(0, .7, seno(u)), cab=(.4 * seno(rampa(f, W("mal"), 6)), 0))
        pose(LUC, OX0 - .45, -1.6, lerp(0, -.7, seno(u)), cab=(-.4 * seno(rampa(f, W("mal"), 6)), 0))
    else:                                     # espalda con espalda, cuidándose
        pose(JAS, OX0 + .27, -1.5, math.pi / 2, brazos={1: (.35, .2, .9), -1: (.35, .2, .9)}, cab=(.15 * math.sin(f * .05), 0))
        pose(LUC, OX0 - .27, -1.5, -math.pi / 2, brazos={1: (.35, .2, .9), -1: (.35, .2, .9)}, cab=(-.15 * math.sin(f * .05 + 1), 0))
        if f >= W("chk"):
            pose(JAS, OX0 + .36, -1.9, .1, brazos={-1: (.1, .3, .4)}); pose(LUC, OX0 - .36, -1.9, -.1, brazos={1: (.1, .3, .4)})
    # convertible: estacionado detrás; en «golpe» se ve llegar
    cx = OX0 if f < W("golpe") else OX0 + lerp(-9, 0.0, cub(rampa(f, W("golpe") - 10, 26)))
    CAR["root"].location = (cx, .55, 0)
    # patrullas
    ver(POL1["root"], poli); ver(POL2["root"], W("mal") <= f < W("chk"))
    if poli:
        f0 = W("policia0") if f < W("gta") else W("mal") - 6
        POL1["root"].location = (OX0 + lerp(13, 4.4, cub(rampa(f, f0, 18))), 1.6, 0); POL1["root"].rotation_euler = (0, 0, .12 * (1 - rampa(f, f0, 18)))
        POL2["root"].location = (OX0 + lerp(-14, -4.4, cub(rampa(f, W("mal"), 20))), 1.5, 0); POL2["root"].rotation_euler = (0, 0, math.pi - .15)
    luces(POL1, f, poli); luces(POL2, f, poli)
    # ---- D1: Jason
    ver(T1["root"], f < W("ejercito") + 20); ver(T2["root"], f < W("ejercito") + 20)
    if f < W("estafa"):
        vestir(JA1); pose(JA1, OX1, -1.0, 0, brazos={1: (.05, .25, .2), -1: (.05, .25, .2)}, cab=(.05 * math.sin(f * .07), 0))
    elif f < W("ejercito"):
        vestir(JA1); pose(JA1, OX1 + 3.4, 1.25, 0, brazos={1: (.7, .1, .6), -1: (.7, .1, .6)}, cab=(.2 * math.sin(f * .08), -.1))
    elif f < W("cayos"):
        vestir(JA1, M_MIL, M_MIL2)
        sal = seno(rampa(f, W("ejercito") + 6, 8)) * (1 - seno(rampa(f, W("ejercito") + 34, 8)))
        pose(JA1, OX1 - 2.5, .7, -.25, brazos={1: (lerp(0, 2.3, sal), lerp(.1, .55, sal), lerp(.1, 2.2, sal))})
    else:
        vestir(JA1, M_TIR, None, manga_piel=True)
        x, y, r, c = ruta([(-.2, -2.3), (-.2, -4.6)], W("cayos") + 4, W("cayos") + 40, f)
        pose(JA1, OX1 + x, y, r if c else -.9, FR(f), .5 if c else 0, cab=(.0, 0), z=.355 if y < -2.5 else 0.0)
    pose(T1, OX1 + 2.7, 2.9, math.pi - .5, brazos={1: (.7, .1, .7), -1: (.7, .1, .7)}, cab=(.1 * math.sin(f * .1), 0))
    pose(T2, OX1 + 4.1, 2.9, math.pi + .5, brazos={1: (.7, .1, .7), -1: (.2, .2, .3)}, cab=(-.12 * math.sin(f * .09), 0))
    LANCHA.rotation_euler = (.03 * math.sin(f * .08), .02 * math.sin(f * .06), 0); LANCHA.location.z = .03 * math.sin(f * .07)
    # ---- D2: Lucia
    guantes = W("papa") <= f < W("carcel")
    for g in GUANTE: ver(g, guantes)
    ver(PAPA["root"], W("papa") <= f < W("carcel")); ver(MAMA["root"], W("familia") <= f < W("carcel")); ver(HER["root"], W("familia") <= f < W("carcel"))
    if f < W("papa"):
        vestir(LU2); pose(LU2, OX2 - 3.2, -1.6, 0, brazos={1: (.05, .25, .2), -1: (.05, .25, .2)}, cab=(.05 * math.sin(f * .07), 0))
    elif f < W("familia"):
        vestir(LU2); g = (f - W("papa")) % 14; golpe = seno(clamp(g / 4)) * (1 - seno(clamp((g - 5) / 5))); lado = 1 if int((f - W("papa")) / 14) % 2 == 0 else -1
        guardia = (.9, .15, 2.0)
        br = {1: guardia, -1: guardia}; br[lado] = (lerp(.9, 1.55, golpe), lerp(.15, .05, golpe), lerp(2.0, .15, golpe))
        pose(LU2, OX2 - 3.2, .12, math.pi, brazos=br)
        SACO_B.rotation_euler = (.12 * math.sin((f - W("papa")) * .45) * (f > W("papa") + 4), 0, 0)
        pose(PAPA, OX2 - 4.4, .1, math.pi + 1.2, brazos={1: (.9, .3, 1.0)}, cab=(.15, -.05))
    elif f < W("carcel"):
        vestir(LU2); pose(LU2, OX2 - 2.3, -.6, 0, brazos={1: (.9, .15, 2.0), -1: (.9, .15, 2.0)})
        pose(PAPA, OX2 - 4.7, 1.3, -.2, brazos={1: (.1, .3, .3)}); pose(MAMA, OX2 - 2.4, 1.2, 0, brazos={-1: (.3, .5, .5)}); pose(HER, OX2 - 1.5, 1.0, .2)
        SACO_B.rotation_euler = (0, 0, 0)
    else:
        vestir(LU2, M_NAR, M_NAR); pose(LU2, OX2 + 3.6, .6, 0, brazos={1: (.0, .12, .1), -1: (.0, .12, .1)}, cab=(.1 * math.sin(f * .05), -.05))


# ============================================================ chequeo / camcheck / render
if OPT.get("chequeo") == "1":
    aa = lambda p: (lambda o: o.name.startswith(p))
    gente = ["JA", "LU", "J1", "T1", "T2", "L2", "PP", "MM", "HH"]
    grupos = {g: aa(g + "_") for g in gente}; grupos.update(pr=aa("pr_"), sl=aa("sl_"), CR=aa("CR_"), PA=aa("PA_"), PB=aa("PB_"))
    pares = [(g, "pr") for g in gente] + [(g, "sl") for g in gente] + [(g, c) for g in ("JA", "LU") for c in ("CR", "PA", "PB")] + \
            [("JA", "LU"), ("J1", "T1"), ("J1", "T2"), ("L2", "PP"), ("L2", "MM"), ("L2", "HH"), ("PP", "MM"), ("MM", "HH"), ("CR", "PA"), ("CR", "PB")]
    k.chequeo(NF, update, grupos, pares, int(OPT.get("muestras", 40)), PROY / "choques.json", [])
elif OPT.get("camcheck"):
    malos = {}
    for f in range(0, NF, 2):
        sc.frame_set(f); update(f); bpy.context.view_layer.update(); c = k.cam.matrix_world.translation
        for o in sc.objects:
            if o.type in ('MESH', 'CURVE') and not o.hide_render and not o.name.startswith(("sky", "nube", "sol_disco")):
                bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
                if all(min(v[i] for v in bb) - .15 <= c[i] <= max(v[i] for v in bb) + .15 for i in range(3)): malos.setdefault(o.name, []).append(f)
    print("CAMARA DENTRO:", len(malos)); [print(" ", n, v[:8]) for n, v in malos.items()]
else:
    k.render(NF, SAL, update)
