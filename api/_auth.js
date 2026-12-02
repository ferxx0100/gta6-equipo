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
