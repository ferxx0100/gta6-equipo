// Registro (bitácora) de cada canal: publicaciones, números, uso de herramientas, gastos, ideas, decisiones y notas.
// Igual que el tablero: cada entrada es un archivo nuevo en Vercel Blob y nunca se borra ni se sobrescribe.
// Para corregir algo se agrega otra entrada que lo diga.
//
// GET  /api/registro?canal=ia            → entradas del canal, de la más nueva a la más vieja
// POST /api/registro { canal, quien, tipo, texto, cantidad, unidad, donde }
// POST /api/registro { canal, quien, accion: 'anular' | 'restaurar', ref }  (eliminar o recuperar una entrada)

import { put, list } from '@vercel/blob';
import { sesionValida, mismoSitio } from './_auth.js';
import { canal, NOMBRES } from './_canales.js';

// Privado salvo que BLOB_ACCESS diga "public": un error en la variable nunca deja los datos abiertos.
const ACCESO = process.env.BLOB_ACCESS === 'public' ? 'public' : 'private';
export const TIPOS = {
  publicacion: 'Publicación',
  numeros: 'Números',
  uso: 'Uso de herramientas',
  gasto: 'Gasto',
  idea: 'Idea',
  decision: 'Decisión',
  nota: 'Nota',
};
const corta = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n);

async function leer(c) {
  const blobs = [];
  let cursor;
  do {
    const r = await list({ prefix: c.bitacora, cursor, limit: 1000 });
    blobs.push(...r.blobs);
    cursor = r.hasMore ? r.cursor : undefined;
  } while (cursor);
  blobs.sort((a, b) => (a.pathname < b.pathname ? 1 : -1));
  const auth = ACCESO === 'private' ? { Authorization: `Bearer ${process.env.BLOB_READ_WRITE_TOKEN}` } : {};
  const out = await Promise.all(blobs.slice(0, 600).map(async (b) => {
    try { const r = await fetch(b.url, { headers: auth }); return r.ok ? await r.json() : null; } catch { return null; }
  }));
  return aplicarMarcas(out.filter(Boolean));
}

// "Eliminar" no borra nada: agrega una marca { tipo: 'anula', ref }. "Recuperar" agrega { tipo: 'restaura', ref }.
// La entrada sigue guardada; la página la esconde y no la suma en los totales.
function aplicarMarcas(todo) {
  const marcas = todo.filter((e) => e.tipo === 'anula' || e.tipo === 'restaura').sort((a, b) => a.ts - b.ts);
  const entradas = todo.filter((e) => TIPOS[e.tipo]);
  const porId = new Map(entradas.map((e) => [e.id, e]));
  for (const m of marcas) {
    const e = porId.get(m.ref);
    if (!e) continue;
    e.anulada = m.tipo === 'anula' ? { quien: m.quien, ts: m.ts } : null;
  }
  return entradas;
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
  const q = new URL(req.url, 'http://x').searchParams;
  try {
    if (req.method === 'GET') {
      const c = canal(String(req.query?.canal || q.get('canal') || ''));
      return res.status(200).json({ canal: c.id, tipos: TIPOS, entradas: await leer(c) });
    }
    if (req.method !== 'POST') { res.setHeader('Allow', 'GET, POST'); return res.status(405).json({ error: 'metodo' }); }
    if (!mismoSitio(req)) return res.status(403).json({ error: 'origen' });
    const b = cuerpo(req);
    const c = canal(String(b.canal || q.get('canal') || ''));
    const quien = String(b.quien || '');
    const tipo = String(b.tipo || '');
    if (b.accion === 'anular' || b.accion === 'restaurar') {
      if (!NOMBRES.includes(quien)) return res.status(400).json({ error: 'datos' });
      const ref = String(b.ref || '');
      const actuales = await leer(c);
      const e = actuales.find((x) => x.id === ref);
      if (!e) return res.status(400).json({ error: 'datos' });
      const quiere = b.accion === 'anular';
      if (!!e.anulada !== quiere) {
        const ts = Date.now();
        const id = `${String(ts).padStart(13, '0')}-${Math.random().toString(36).slice(2, 8)}`;
        await put(`${c.bitacora}${id}.json`, JSON.stringify({ id, ts, canal: c.id, quien, tipo: quiere ? 'anula' : 'restaura', ref }), {
          access: ACCESO, addRandomSuffix: false, allowOverwrite: false, contentType: 'application/json',
        });
      }
      return res.status(200).json({ canal: c.id, tipos: TIPOS, entradas: await leer(c) });
    }
    if (!NOMBRES.includes(quien) || !TIPOS[tipo]) return res.status(400).json({ error: 'datos' });
    const texto = corta(b.texto, 600);
    const num = b.cantidad === '' || b.cantidad == null ? null : Number(b.cantidad);
    const cantidad = num != null && Number.isFinite(num) && Math.abs(num) < 1e12 ? num : null;
    if (!texto && cantidad == null) return res.status(400).json({ error: 'vacio' });
    const ts = Date.now();
    const id = `${String(ts).padStart(13, '0')}-${Math.random().toString(36).slice(2, 8)}`;
    const entrada = { id, ts, canal: c.id, quien, tipo, texto, cantidad, unidad: corta(b.unidad, 40), donde: corta(b.donde, 60) };
    await put(`${c.bitacora}${id}.json`, JSON.stringify(entrada), {
      access: ACCESO, addRandomSuffix: false, allowOverwrite: false, contentType: 'application/json',
    });
    return res.status(200).json({ canal: c.id, tipos: TIPOS, entradas: await leer(c) });
  } catch (e) {
    console.error(e);
    return res.status(500).json({ error: 'servidor' });
  }
}
