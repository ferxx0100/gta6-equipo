// Tablero del equipo. El plan de tareas está en _plan.js y la lógica en _motor.js.
//
// GET  /api/tareas              → papeles, tareas abiertas y resumen del historial
// GET  /api/tareas?historial=1  → todas las tareas terminadas o marcadas "no aplica"
// POST /api/tareas  { accion, id, quien, valor }
//   accion: ptomar | psoltar (papeles), tomar | soltar | estado (tareas)
//   valor (solo con "estado"): pendiente | en_proceso | terminada | no_aplica

import { sesionValida } from './_auth.js';
import { leerRegistros, escribirRegistro, calcular, ESTADOS, NOMBRES, PAPELES } from './_motor.js';

const CERRADAS = ['terminada', 'no_aplica'];
const campos = (t) => ({
  id: t.id, titulo: t.titulo, desc: t.desc, tipo: t.tipo, seccion: t.seccion, fecha: t.fecha, hora: t.hora,
  orden: t.orden, papel: t.papel, dueno: t.dueno, estado: t.estado, atrasada: t.atrasada, marco: t.marco, cuando: t.cuando,
});

function respuesta(c, conHistorial) {
  const abiertas = c.tareas.filter((t) => !CERRADAS.includes(t.estado)).map(campos);
  const cerradas = c.tareas.filter((t) => CERRADAS.includes(t.estado));
  const hechas = {};
  for (const n of NOMBRES) hechas[n] = cerradas.filter((t) => t.estado === 'terminada' && (t.marco === n || t.dueno === n)).length;
  const out = { hoy: c.hoy, nombres: NOMBRES, papeles: c.papeles, tareas: abiertas, hechas, totalHechas: cerradas.length };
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
    if (req.method === 'GET') {
      const historial = String(req.query?.historial || new URL(req.url, 'http://x').searchParams.get('historial') || '') === '1';
      return res.status(200).json(respuesta(calcular(await leerRegistros()), historial));
    }
    if (req.method !== 'POST') { res.setHeader('Allow', 'GET, POST'); return res.status(405).json({ error: 'metodo' }); }

    const { accion, id, quien, valor } = cuerpo(req);
    if (!NOMBRES.includes(quien)) return res.status(400).json({ error: 'datos' });
    const registros = await leerRegistros();
    const c = calcular(registros);

    if (accion === 'ptomar' || accion === 'psoltar') {
      const p = c.papeles.find((x) => x.id === id);
      if (!p) return res.status(400).json({ error: 'datos' });
      if (accion === 'ptomar') {
        if (!p.duenos.includes(quien)) {
          if (p.duenos.length >= p.lugares) return res.status(409).json({ error: 'lleno', ...respuesta(c) });
          await escribirRegistro('ptomar', id, quien);
        }
      } else if (p.duenos.includes(quien)) {
        await escribirRegistro('psoltar', id, quien);
      }
    } else if (accion === 'tomar' || accion === 'soltar' || accion === 'estado') {
      const t = c.tareas.find((x) => x.id === id);
      if (!t) return res.status(400).json({ error: 'datos' });
      if (accion === 'tomar') {
        if (t.dueno && t.dueno !== quien) return res.status(409).json({ error: 'ocupada', ...respuesta(c) });
        if (t.dueno !== quien) await escribirRegistro('tomar', id, quien);
      } else if (accion === 'soltar') {
        if (t.dueno === quien) await escribirRegistro('soltar', id, quien);
      } else {
        if (!ESTADOS.includes(valor)) return res.status(400).json({ error: 'datos' });
        if (t.estado !== valor) await escribirRegistro('estado', id, quien, valor);
      }
    } else {
      return res.status(400).json({ error: 'datos' });
    }
    return res.status(200).json(respuesta(calcular(await leerRegistros())));
  } catch (e) {
    console.error(e);
    return res.status(500).json({ error: 'servidor' });
  }
}

