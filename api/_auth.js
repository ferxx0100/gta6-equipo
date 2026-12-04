// Sesión del equipo: una cookie con la huella de la clave (nunca la clave misma).
// La clave vive solo en la variable EQUIPO_CLAVE de Vercel.
import { createHash, timingSafeEqual } from 'node:crypto';

export const COOKIE = 'gta6';
export const huella = (clave) => createHash('sha256').update('gta6-equipo:' + String(clave).trim()).digest('hex');

export function sesionValida(req) {
  const clave = process.env.EQUIPO_CLAVE;
  if (!clave) return false;
  const m = String(req.headers.cookie || '').match(/(?:^|;\s*)gta6=([a-f0-9]{64})/);
  if (!m) return false;
  const a = Buffer.from(m[1]), b = Buffer.from(huella(clave));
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
