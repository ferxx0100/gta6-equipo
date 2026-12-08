import { timingSafeEqual } from 'node:crypto';
import { COOKIE, huella, cookieNueva, SESION_DIAS } from './_auth.js';

function leerClave(req) {
  let b = req.body;
  if (typeof b === 'string') {
    try { b = JSON.parse(b); } catch { b = Object.fromEntries(new URLSearchParams(b)); }
  }
  return String((b && b.clave) || '');
}

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') { res.statusCode = 303; res.setHeader('Location', '/'); return res.end(); }
  const clave = process.env.EQUIPO_CLAVE;
  const dada = leerClave(req);
  const ok = !!clave && dada.trim().length > 0 && (() => {
    const a = Buffer.from(huella(dada)), b = Buffer.from(huella(clave));
    return timingSafeEqual(a, b);
  })();
  if (!ok) {
    await new Promise((r) => setTimeout(r, 700));
    res.statusCode = 303; res.setHeader('Location', '/?error=1'); return res.end();
  }
  const valor = cookieNueva(clave);
  if (!valor) { res.statusCode = 303; res.setHeader('Location', '/?error=1'); return res.end(); }
  res.setHeader('Set-Cookie', `${COOKIE}=${valor}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${SESION_DIAS * 86400}`);
  res.statusCode = 303; res.setHeader('Location', '/'); return res.end();
}
