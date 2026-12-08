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
//   accion "mapa" { id, valor: enlace del mapa de GTABase o vacío }: guarda la ubicación exacta de un clip (ver enlaceMapa en _motor.js).
//   accion "llegar" { id, valor: texto o vacío }: "Cómo llegar" al punto de salida del clip (ver notaLlegar en _motor.js).
//   La foto del punto de salida va aparte, en /api/foto.

import { sesionValida, mismoSitio } from './_auth.js';
import { leerRegistros, escribirRegistro, calcular, ESTADOS, marcarClip, esPasoClip, enlaceMapa, notaLlegar, idClipValido, NOMBRES } from './_motor.js';
import { canal, CANALES } from './_canales.js';

const CERRADAS = ['terminada', 'no_aplica'];
const campos = (t) => ({
  id: t.id, titulo: t.titulo, desc: t.desc, tipo: t.tipo, seccion: t.seccion, fecha: t.fecha, vence: t.vence, hora: t.hora,
  orden: t.orden, papel: t.papel, dueno: t.dueno, estado: t.estado, atrasada: t.atrasada, marco: t.marco, cuando: t.cuando,
});

function respuesta(c, conHistorial) {
  const abiertas = c.tareas.filter((t) => !CERRADAS.includes(t.estado)).map(campos);
  const cerradas = c.tareas.filter((t) => CERRADAS.includes(t.estado));
  const hechas = {};
  for (const n of NOMBRES) hechas[n] = cerradas.filter((t) => t.estado === 'terminada' && (t.marco === n || t.dueno === n)).length;
  const out = { hoy: c.hoy, nombres: NOMBRES, papeles: c.papeles, tareas: abiertas, hechas, totalHechas: cerradas.length, clips: c.clips, mapas: c.mapas, fotos: c.fotos, llegar: c.llegar };
  // Pasos de cada clip (voz, tomas, edición y publicación), abiertos y cerrados: con ellos la página calcula el estado del clip.
  out.pasos = c.tareas.filter(esPasoClip).map((t) => ({ id: t.id, fecha: t.fecha, papel: t.papel, titulo: t.titulo, estado: t.estado, dueno: t.dueno, marco: t.marco, atrasada: t.atrasada, cuando: t.cuando }));
  if (conHistorial) out.historial = cerradas.sort((a, b) => (b.cuando || 0) - (a.cuando || 0)).map(campos);
  // Versión publicada (el commit que sirve Vercel), para verla en Más. Fuera de Vercel no hay commit.
  const sha = String(process.env.VERCEL_GIT_COMMIT_SHA || '');
  out.version = sha ? { commit: sha.slice(0, 7), mensaje: String(process.env.VERCEL_GIT_COMMIT_MESSAGE || '').split('\n')[0].slice(0, 100) } : null;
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
    if (!mismoSitio(req)) return res.status(403).json({ error: 'origen' });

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
      if (!(await marcarClip(k, c, String(id || ''), valor, quien, b.completo))) return res.status(400).json({ error: 'datos' });
    } else if (accion === 'mapa') {
      // Ubicación exacta de un clip en GTABase. valor vacío la quita (se guarda como otra marca; nada se borra).
      const cid = String(id || '');
      if (!idClipValido(cid)) return res.status(400).json({ error: 'datos' });
      const vacio = !String(valor || '').trim();
      const url = vacio ? null : enlaceMapa(valor);
      if (!vacio && !url) return res.status(400).json({ error: 'mapa' });
      const antes = c.mapas[cid] ? c.mapas[cid].url : null;
      if ((url || null) !== antes) await escribirRegistro(k, 'mapa', cid, quien, url ? Buffer.from(url, 'utf8').toString('base64url') : '0');
    } else if (accion === 'llegar') {
      const cid = String(id || '');
      if (!idClipValido(cid)) return res.status(400).json({ error: 'datos' });
      const vacio = !String(valor || '').trim();
      const t = vacio ? null : notaLlegar(valor);
      if (!vacio && !t) return res.status(400).json({ error: 'llegar' });
      const antes = c.llegar[cid] ? c.llegar[cid].texto : null;
      if ((t || null) !== antes) await escribirRegistro(k, 'llegar', cid, quien, t ? Buffer.from(t, 'utf8').toString('base64url') : '0');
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

