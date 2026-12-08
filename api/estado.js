// Estado de GTA 6 para Claude (y para el equipo): cómo va cada clip y qué tareas siguen abiertas.
// Así las tareas programadas de Claude ven lo mismo que se ve en la página, sin que nada se borre.
//
// Entrar: con la sesión del equipo (cookie) o con la clave de Claude (Authorization: Bearer <CLAUDE_CLAVE>).
// GET  /api/estado               → JSON: marcas de cada clip (etapa, hecho, quién, cuándo), el enlace exacto de GTABase
//                                   de cada clip que lo tiene (mapas), "Cómo llegar" (llegar), los clips con foto (fotos), tareas abiertas y papeles.
// GET  /api/estado?formato=texto → el mismo resumen en texto, en español.
// POST /api/estado { accion: "clip", id, valor: "<etapa>-si" | "<etapa>-no", completo }  (solo con la clave de Claude)
//   Marca una etapa de un clip a nombre de "Claude", por ejemplo "drive-si" cuando el archivo ya está en Drive.
//   Etapas: ETAPAS_CLIP en _motor.js. Los clips y sus rutas están en index.html (CLIPS, CORTOS, RESERVA, VIDEO_LARGO y RUTAS).

import { sesionValida, claudeValido } from './_auth.js';
import { leerRegistros, calcular, marcarClip, esPasoClip, ETAPAS_CLIP } from './_motor.js';
import { canal } from './_canales.js';

const CERRADAS = ['terminada', 'no_aplica'];

function resumen(c) {
  const abiertas = c.tareas.filter((t) => !CERRADAS.includes(t.estado))
    .map((t) => ({ id: t.id, titulo: t.titulo, fecha: t.fecha, vence: t.vence || null, papel: t.papel || null, dueno: t.dueno || null, estado: t.estado, atrasada: !!t.atrasada }));
  const clips = {};
  for (const [id, v] of Object.entries(c.clips)) {
    clips[id] = Object.fromEntries(Object.entries(v.etapas).map(([e, x]) => [e, { hecho: x.hecho, quien: x.quien, cuando: new Date(x.ts).toISOString() }]));
  }
  // Pasos de los clips de la semana (voz, tomas, edición, publicar), abiertos y cerrados.
  const pasos = c.tareas.filter(esPasoClip)
    .map((t) => ({ fecha: t.fecha, papel: t.papel, estado: t.estado, dueno: t.dueno || null, marco: t.marco || null }));
  return { hoy: c.hoy, etapas: ETAPAS_CLIP, clips, mapas: Object.fromEntries(Object.entries(c.mapas || {}).map(([k, v]) => [k, v.url])), llegar: Object.fromEntries(Object.entries(c.llegar || {}).map(([k, v]) => [k, v.texto])), fotos: Object.keys(c.fotos || {}).sort(), pasos, tareas: abiertas, papeles: c.papeles.map((p) => ({ id: p.id, nombre: p.nombre, duenos: p.duenos })) };
}

function texto(r) {
  const l = [`GTA 6 · estado al ${r.hoy}`, '', 'CLIPS (solo los que tienen alguna marca; los demás siguen "Por grabar")'];
  const ids = Object.keys(r.clips).sort();
  if (!ids.length) l.push('- Ningún clip marcado todavía.');
  for (const id of ids) {
    const et = Object.entries(r.clips[id]);
    l.push(`- ${id}: ` + et.map(([e, x]) => `${e} ${x.hecho ? 'sí' : 'no'} (${x.quien}, ${x.cuando.slice(0, 16).replace('T', ' ')} UTC)`).join('; '));
  }
  l.push('', 'UBICACIÓN EXACTA EN GTABASE (los clips que no salen aquí todavía no la tienen)');
  const conMapa = Object.keys(r.mapas || {}).sort();
  if (!conMapa.length) l.push('- Ningún clip la tiene todavía.');
  for (const id of conMapa) l.push(`- ${id}: ${r.mapas[id]}`);
  l.push('', 'CÓMO LLEGAR (nota del equipo)');
  const conNota = Object.keys(r.llegar || {}).sort();
  if (!conNota.length) l.push('- Ningún clip la tiene todavía.');
  for (const id of conNota) l.push(`- ${id}: ${r.llegar[id]}`);
  l.push('', 'CON FOTO DEL PUNTO DE SALIDA: ' + ((r.fotos || []).join(', ') || 'ninguno todavía'));
  l.push('', 'TAREAS ABIERTAS');
  if (!r.tareas.length) l.push('- Ninguna.');
  for (const t of r.tareas.sort((a, b) => (a.fecha < b.fecha ? -1 : 1))) {
    l.push(`- ${t.fecha}${t.vence ? ' (vence ' + t.vence + ')' : ''} · ${t.titulo} · ${t.dueno || 'sin dueño'} · ${t.estado}${t.atrasada ? ' · ATRASADA' : ''}`);
  }
  l.push('', 'TRABAJOS FIJOS');
  for (const p of r.papeles) l.push(`- ${p.nombre}: ${p.duenos.length ? p.duenos.join(', ') : 'nadie'}`);
  return l.join('\n') + '\n';
}

function cuerpo(req) {
  let b = req.body;
  if (typeof b === 'string') { try { b = JSON.parse(b); } catch { b = {}; } }
  return b || {};
}

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  const esClaude = claudeValido(req);
  if (!esClaude && !sesionValida(req)) return res.status(401).json({ error: 'sin_sesion' });
  if (!process.env.BLOB_READ_WRITE_TOKEN) return res.status(503).json({ error: 'sin_almacen' });
  try {
    const k = canal('gta6');
    if (req.method === 'GET') {
      const r = resumen(calcular(k, await leerRegistros(k)));
      const q = new URL(req.url, 'http://x').searchParams;
      if (String(req.query?.formato || q.get('formato') || '') === 'texto') {
        res.setHeader('Content-Type', 'text/plain; charset=utf-8');
        return res.status(200).send(texto(r));
      }
      return res.status(200).json(r);
    }
    if (req.method !== 'POST') { res.setHeader('Allow', 'GET, POST'); return res.status(405).json({ error: 'metodo' }); }
    if (!esClaude) return res.status(403).json({ error: 'solo_claude' });
    const b = cuerpo(req);
    if (b.accion !== 'clip') return res.status(400).json({ error: 'datos' });
    const c = calcular(k, await leerRegistros(k));
    if (!(await marcarClip(k, c, String(b.id || ''), b.valor, 'Claude', b.completo))) return res.status(400).json({ error: 'datos' });
    return res.status(200).json(resumen(calcular(k, await leerRegistros(k))));
  } catch (e) {
    console.error(e);
    return res.status(500).json({ error: 'servidor' });
  }
}
