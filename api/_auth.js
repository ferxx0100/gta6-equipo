// Sesión del equipo (desde el 8 de diciembre de 2026): una cookie firmada, con la fecha en que se entró.
// Valor: v1.<fecha en base 36>.<firma>. La firma es HMAC-SHA256 con un secreto del servidor sobre la fecha y la huella de la clave.
// - Nunca lleva la clave ni su huella: si alguien copia la cookie, no sirve para adivinar la clave.
// - Vence a los 60 días; luego se vuelve a escribir la clave.
// - Cambiar EQUIPO_CLAVE (o SESION_SECRETO) saca a todos de una vez.
// El secreto es SESION_SECRETO (variable de Vercel, 32 caracteres o más). Si no está, se deriva del token de Blob, que ya es secreto.
// middleware.js revisa lo mismo con WebCrypto: si cambia uno, cambia el otro.
import { createHash, createHmac, timingSafeEqual } from 'node:crypto';

export const COOKIE = 'gta6';
export const SESION_DIAS = 60;
export const huella = (clave) => createHash('sha256').update('gta6-equipo:' + String(clave).trim()).digest('hex');

export function secretoSesion() {
  const s = String(process.env.SESION_SECRETO || '').trim();
  if (s.length >= 32) return s;
  const t = String(process.env.BLOB_READ_WRITE_TOKEN || '').trim();
  return t ? 'blob:' + t : null;
}

const firma = (sec, clave, ts) => createHmac('sha256', sec).update(`v1.${ts}.${huella(clave)}`).digest('hex');

// Valor de la cookie para quien acaba de escribir bien la clave (null si falta el secreto).
export function cookieNueva(clave) {
  const sec = secretoSesion();
  if (!sec) return null;
  const ts = Date.now().toString(36);
  return `v1.${ts}.${firma(sec, clave, ts)}`;
}

export function sesionValida(req) {
  const clave = process.env.EQUIPO_CLAVE, sec = secretoSesion();
  if (!clave || !sec) return false;
  const m = String(req.headers.cookie || '').match(/(?:^|;\s*)gta6=v1\.([0-9a-z]{6,12})\.([a-f0-9]{64})(?:;|$)/);
  if (!m) return false;
  const edad = Date.now() - parseInt(m[1], 36);
  if (!(edad > -300000 && edad < SESION_DIAS * 86400000)) return false;
  const a = Buffer.from(m[2]), b = Buffer.from(firma(sec, clave, m[1]));
  return a.length === b.length && timingSafeEqual(a, b);
}

// Clave de Claude (variable CLAUDE_CLAVE en Vercel), para /api/estado. Va en el encabezado "Authorization: Bearer <clave>".
// Es distinta de la del equipo: se puede cambiar o quitar sin sacar a nadie del sitio.
export function claudeValido(req) {
  const clave = process.env.CLAUDE_CLAVE;
  if (!clave || clave.trim().length < 16) return false;
  const h = req.headers.authorization || req.headers.Authorization || '';
  const m = String(h).match(/^Bearer\s+(.+)$/);
  if (!m) return false;
  const a = createHash('sha256').update(m[1].trim()).digest();
  const b = createHash('sha256').update(clave.trim()).digest();
  return timingSafeEqual(a, b);
}

// Para todo POST con la sesión del equipo: el cuerpo tiene que ser JSON (un formulario de otra página no puede mandarlo
// sin permiso del navegador) y, si el navegador dice de dónde viene (Origin), tiene que ser de este mismo sitio.
export function mismoSitio(req) {
  if (!/^application\/json\b/i.test(String(req.headers['content-type'] || ''))) return false;
  const o = req.headers.origin;
  if (!o) return true;
  try { return new URL(o).host === String(req.headers['x-forwarded-host'] || req.headers.host || ''); } catch { return false; }
}
