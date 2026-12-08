// Foto del punto de salida de cada clip (desde el 8 de diciembre de 2026).
// La toma el equipo en su propio juego (una captura de pantalla) y la sube desde la tarjeta del clip.
// Así quien graba ve exactamente dónde empezar, además del enlace de GTABase y de "Cómo llegar".
//
// POST /api/foto { canal, id, quien, foto: "data:image/jpeg;base64,…" }  → guarda la foto y agrega un registro "foto"
// POST /api/foto { canal, id, quien, foto: "" }                           → la quita (agrega otra marca; nada se borra)
// GET  /api/foto?canal=gta6&id=<clip>&f=<archivo>                         → la foto (solo con la sesión del equipo)
//
// La foto vive en fotos/<canal>/<clip>/<archivo>.jpg, aparte de los registros, y nunca se borra ni se sobrescribe.
// La página la achica antes de subirla (máximo 1600 px, JPEG). Aquí solo se aceptan JPEG de hasta 1.5 MB.

import { put, get } from '@vercel/blob';
import { sesionValida, mismoSitio } from './_auth.js';
import { leerRegistros, escribirRegistro, calcular, idClipValido, ACCESO, NOMBRES } from './_motor.js';
import { canal } from './_canales.js';

const MAX = 1.5 * 1024 * 1024;
const ARCHIVO = /^\d{13}-[a-z0-9]{6}$/;

const ruta = (k, cid, f) => `fotos/${k.id}/${cid}/${f}.jpg`;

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
      const k = canal(String(q.get('canal') || ''));
      const cid = String(q.get('id') || ''), f = String(q.get('f') || '');
      if (!idClipValido(cid) || !ARCHIVO.test(f)) return res.status(400).json({ error: 'datos' });
      const r = await get(ruta(k, cid, f), { access: ACCESO });
      if (!r || r.statusCode !== 200) return res.status(404).json({ error: 'no_esta' });
      const buf = Buffer.from(await new Response(r.stream).arrayBuffer());
      // El archivo nunca cambia: se puede guardar en el teléfono, pero solo en él (private).
      res.setHeader('Cache-Control', 'private, max-age=31536000, immutable');
      res.setHeader('Content-Type', 'image/jpeg');
      res.setHeader('X-Content-Type-Options', 'nosniff');
      res.setHeader('Content-Security-Policy', "default-src 'none'; sandbox");
      return res.status(200).send(buf);
    }
    if (req.method !== 'POST') { res.setHeader('Allow', 'GET, POST'); return res.status(405).json({ error: 'metodo' }); }
    if (!mismoSitio(req)) return res.status(403).json({ error: 'origen' });

    const b = cuerpo(req);
    const k = canal(String(b.canal || ''));
    const cid = String(b.id || '');
    if (!NOMBRES.includes(b.quien) || !idClipValido(cid)) return res.status(400).json({ error: 'datos' });
    const texto = String(b.foto || '');
    if (!texto) {
      const c = calcular(k, await leerRegistros(k));
      if (c.fotos[cid]) await escribirRegistro(k, 'foto', cid, b.quien, '0');
      return res.status(200).json({ ok: true, foto: null });
    }
    const m = /^data:image\/jpeg;base64,([A-Za-z0-9+/]+=*)$/.exec(texto);
    if (!m) return res.status(400).json({ error: 'foto' });
    const buf = Buffer.from(m[1], 'base64');
    // JPEG: empieza con FF D8 FF y termina con FF D9.
    if (buf.length < 1000 || buf.length > MAX || buf[0] !== 0xff || buf[1] !== 0xd8 || buf[2] !== 0xff) return res.status(400).json({ error: 'foto' });
    const f = String(Date.now()).padStart(13, '0') + '-' + Math.random().toString(36).slice(2, 8).padEnd(6, '0');
    await put(ruta(k, cid, f), buf, { access: ACCESO, addRandomSuffix: false, allowOverwrite: false, contentType: 'image/jpeg' });
    await escribirRegistro(k, 'foto', cid, b.quien, f);
    return res.status(200).json({ ok: true, foto: { f, quien: b.quien } });
  } catch (e) {
    console.error(e);
    return res.status(500).json({ error: 'servidor' });
  }
}
