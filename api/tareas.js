// Tablero del equipo. Los planes están en _plan.js (GTA 6), _plan-ia.js y _plan-finanzas.js y la lógica en _motor.js.
//
// Todas las rutas aceptan ?canal=gta6|ia|finanzas (o "canal" en el cuerpo). Sin canal se usa gta6.
// GET  /api/tareas              → papeles, tareas abiertas y resumen del historial
// GET  /api/tareas?historial=1  → todas las tareas terminadas o marcadas "no aplica"
// POST /api/tareas  { accion, id, quien, valor }
//   accion: ptomar | psoltar (papeles), tomar | soltar | estado (tareas), crear { titulo, libre }
//   valor (solo con "estado"): pendiente | en_proceso | terminada | no_aplica
//   accion "clip" { id, valor: <etapa>-si | <etapa>-no, completo }: marca una etapa de un clip (ver ETAPAS_CLIP en _motor.js).
//   Si el id es d-AAAA-MM-DD (clip de ese día), cierra las tareas abiertas de ese día que ya quedaron atrás:
//   grabado → tomas; drive → tomas y edición; una plataforma → voz, tomas y edición; con completo (todas sus redes) → también publicar.
//   Se siguen aceptando las marcas viejas: pendiente | grabado | subido.

import { sesionValida } from './_auth.js';
import { leerRegistros, escribirRegistro, calcular, ESTADOS, marcaClip, NOMBRES } from './_motor.js';
import { canal, CANALES } from './_canales.js';

const CERRADAS = ['terminada', 'no_aplica'];
const PASOS_CLIP = ['voz', 'grabar', 'clip', 'publica'];
const campos = (t) => ({
  id: t.id, titulo: t.titulo, desc: t.desc, tipo: t.tipo, seccion: t.seccion, fecha: t.fecha, hora: t.hora,
  orden: t.orden, papel: t.papel, dueno: t.dueno, estado: t.estado, atrasada: t.atrasada, marco: t.marco, cuando: t.cuando,
});

function respuesta(c, conHistorial) {
  const abiertas = c.tareas.filter((t) => !CERRADAS.includes(t.estado)).map(campos);
  const cerradas = c.tareas.filter((t) => CERRADAS.includes(t.estado));
  const hechas = {};
  for (const n of NOMBRES) hechas[n] = cerradas.filter((t) => t.estado === 'terminada' && (t.marco === n || t.dueno === n)).length;
  const out = { hoy: c.hoy, nombres: NOMBRES, papeles: c.papeles, tareas: abiertas, hechas, totalHechas: cerradas.length, clips: c.clips };
  // Pasos de cada clip (voz, tomas, edición y publicación), abiertos y cerrados: con ellos la página calcula el estado del clip.
  out.pasos = c.tareas.filter((t) => PASOS_CLIP.includes(t.papel)).map((t) => ({ id: t.id, fecha: t.fecha, papel: t.papel, titulo: t.titulo, estado: t.estado, dueno: t.dueno, marco: t.marco, atrasada: t.atrasada }));
  if (conHistorial) out.historial = cerradas.sort((a, b) => (b.cuando || 0) - (a.cuando || 0)).map(campos);
  return out;
}

function cuerpo(req) {
  let b = req.body;
  if (typeof b === 'string') { try { b = JSON.parse(b); } catch { b = {}; } }
  return b || {};
}

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (!sesionValida(req)) return res.status(401).json({ error: 'sin_sesion' });
  if (!process.env.BLOB_READ_WRITE_TOKEN) return res.status(503).json({ error: 'sin_almacen' });
  try {
    const q = new URL(req.url, 'http://x').searchParams;
    if (req.method === 'GET') {
      const c = canal(String(req.query?.canal || q.get('canal') || ''));
      const historial = String(req.query?.historial || q.get('historial') || '') === '1';
      return res.status(200).json({ canal: c.id, canales: Object.values(CANALES).map((x) => ({ id: x.id, nombre: x.nombre })), ...respuesta(calcular(c, await leerRegistros(c)), historial) });
    }
    if (req.method !== 'POST') { res.setHeader('Allow', 'GET, POST'); return res.status(405).json({ error: 'metodo' }); }

    const b = cuerpo(req);
    const { accion, id, quien, valor } = b;
    const k = canal(String(b.canal || q.get('canal') || ''));
    if (!NOMBRES.includes(quien)) return res.status(400).json({ error: 'datos' });
    const registros = await leerRegistros(k);
    const c = calcular(k, registros);

    if (accion === 'crear') {
      const titulo = String(b.titulo || '').replace(/[\u0000-\u001f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 120);
      if (titulo.length < 3) return res.status(400).json({ error: 'datos' });
      const nuevo = 'n-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
      await escribirRegistro(k, 'crear', nuevo, quien, (b.libre ? 'L' : 'M') + '.' + Buffer.from(titulo, 'utf8').toString('base64url'));
    } else if (accion === 'clip') {
      const cid = String(id || '');
      const m = marcaClip(valor);
      if (!/^[a-z0-9][a-z0-9-]{1,40}$/.test(cid) || !m) return res.status(400).json({ error: 'datos' });
      const antes = c.clips[cid] && m.etapa ? c.clips[cid].etapas[m.etapa] : null;
      if (!m.etapa || !antes || antes.hecho !== m.hecho) await escribirRegistro(k, 'clip', cid, quien, valor);
      const dia = cid.match(/^d-(\d{4}-\d{2}-\d{2})$/);
      let cierra = [];
      if (m.vieja === 'grabado' || m.etapa === 'grabado') cierra = ['grabar'];
      else if (m.vieja === 'subido') cierra = PASOS_CLIP;
      else if (m.etapa === 'drive') cierra = ['grabar', 'clip'];
      else if (m.etapa) cierra = b.completo === true ? PASOS_CLIP : ['voz', 'grabar', 'clip'];
      if (dia && (m.hecho || m.vieja) && cierra.length) {
        for (const t of c.tareas) {
          if (t.fecha === dia[1] && cierra.includes(t.papel) && !CERRADAS.includes(t.estado)) await escribirRegistro(k, 'estado', t.id, quien, 'terminada');
        }
      }
    } else if (accion === 'ptomar' || accion === 'psoltar') {
      const p = c.papeles.find((x) => x.id === id);
      if (!p) return res.status(400).json({ error: 'datos' });
      if (accion === 'ptomar') {
        if (!p.duenos.includes(quien)) {
          if (p.duenos.length >= p.lugares) return res.status(409).json({ error: 'lleno', ...respuesta(c) });
          await escribirRegistro(k, 'ptomar', id, quien);
        }
      } else if (p.duenos.includes(quien)) {
        await escribirRegistro(k, 'psoltar', id, quien);
      }
    } else if (accion === 'tomar' || accion === 'soltar' || accion === 'estado') {
      const t = c.tareas.find((x) => x.id === id);
      if (!t) return res.status(400).json({ error: 'datos' });
      if (accion === 'tomar') {
        if (t.dueno && t.dueno !== quien) return res.status(409).json({ error: 'ocupada', ...respuesta(c) });
        if (t.dueno !== quien) await escribirRegistro(k, 'tomar', id, quien);
      } else if (accion === 'soltar') {
        if (t.dueno === quien) await escribirRegistro(k, 'soltar', id, quien);
      } else {
        if (!ESTADOS.includes(valor)) return res.status(400).json({ error: 'datos' });
        if (t.estado !== valor) await escribirRegistro(k, 'estado', id, quien, valor);
      }
    } else {
      return res.status(400).json({ error: 'datos' });
    }
    return res.status(200).json({ canal: k.id, ...respuesta(calcular(k, await leerRegistros(k))) });
  } catch (e) {
    console.error(e);
    return res.status(500).json({ error: 'servidor' });
  }
}

