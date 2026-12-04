// Versión publicada: el commit que está sirviendo el dominio. No pide sesión (middleware.js la deja pasar)
// y solo dice el commit corto y el entorno; nada del tablero. Sirve para comprobar, después de publicar,
// que el dominio ya tiene lo último: debe dar el mismo commit que `main`.

export default function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  const sha = String(process.env.VERCEL_GIT_COMMIT_SHA || '');
  return res.status(200).json({ commit: sha.slice(0, 7) || null, entorno: process.env.VERCEL_ENV || null });
}
