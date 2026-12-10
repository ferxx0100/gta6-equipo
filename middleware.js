// Protege todo el sitio con la clave del equipo (variable EQUIPO_CLAVE en Vercel).
// Sin sesión: las páginas muestran la pantalla de entrada y /api responde 401.

// /api/estado se protege solo: acepta la sesión del equipo o la clave de Claude (ver api/estado.js).
// /api/version es pública: solo dice el commit publicado (ver api/version.js).
// Corre en todas las rutas. Las libres se revisan aquí abajo y van exactas (no "todo lo que empiece con api/estado"),
// para que un archivo nuevo no quede abierto sin querer.
const LIBRES = /^\/api\/(?:entrar|estado|version)(?:\.js)?\/?$/;

const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
async function huella(clave) {
  const datos = new TextEncoder().encode('gta6-equipo:' + String(clave).trim());
  return hex(await crypto.subtle.digest('SHA-256', datos));
}
// Lo mismo que sesionValida en api/_auth.js: cookie v1.<fecha>.<firma HMAC>, que vence a los 60 días.
function secretoSesion() {
  const s = String(process.env.SESION_SECRETO || '').trim();
  if (s.length >= 32) return s;
  const t = String(process.env.BLOB_READ_WRITE_TOKEN || '').trim();
  return t ? 'blob:' + t : null;
}
async function sesionValida(request, clave) {
  const sec = secretoSesion();
  if (!clave || !sec) return false;
  const m = (request.headers.get('cookie') || '').match(/(?:^|;\s*)gta6=v1\.([0-9a-z]{6,12})\.([a-f0-9]{64})(?:;|$)/);
  if (!m) return false;
  const edad = Date.now() - parseInt(m[1], 36);
  if (!(edad > -300000 && edad < 60 * 86400000)) return false;
  const enc = new TextEncoder();
  const llave = await crypto.subtle.importKey('raw', enc.encode(sec), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const debe = hex(await crypto.subtle.sign('HMAC', llave, enc.encode(`v1.${m[1]}.${await huella(clave)}`)));
  // Comparación en tiempo constante.
  let dif = 0;
  for (let i = 0; i < 64; i++) dif |= debe.charCodeAt(i) ^ m[2].charCodeAt(i);
  return dif === 0;
}
// Encabezados de seguridad de todo lo que sale de aquí (la pantalla de entrada y los 401).
const SEGURIDAD = {
  'X-Frame-Options': 'DENY', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'same-origin',
  'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
};

const seguir = () => new Response(null, { headers: { 'x-middleware-next': '1' } });

function pantalla(error, sinClave) {
  const aviso = sinClave
    ? '<p class="msg">Falta configurar la clave del equipo en Vercel (variable EQUIPO_CLAVE).</p>'
    : error ? '<p class="msg">La clave no es correcta. Inténtalo otra vez.</p>' : '';
  return `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Hex Records</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@400;600&family=Orbitron:wght@700&display=swap">
<style>:root{color-scheme:dark;--bg:#0c1011;--sf:#141a1b;--ink:#edf4f3;--mut:#a3b4b2;--line:#3b4749;--aqua:#7ee8df;--red:#ff7d6e}
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--bg);color:var(--ink);font:16px/1.5 'Chakra Petch',system-ui,sans-serif;padding:24px 16px}
form{width:min(100%,380px);background:var(--sf);border:1px solid var(--line);border-radius:12px;padding:26px 22px}
.lbl{font:700 13px Orbitron,sans-serif;text-transform:uppercase;letter-spacing:.2em;color:var(--aqua)}
h1{font:600 30px/1.1 'Chakra Petch',sans-serif;margin:14px 0 6px}p{color:var(--mut);margin:0 0 18px}
input{width:100%;min-height:52px;border:1px solid var(--line);border-radius:8px;padding:0 14px;font:600 17px 'Chakra Petch',sans-serif;background:var(--bg);color:var(--ink)}
input:focus{outline:2px solid var(--aqua);outline-offset:0;border-color:transparent}
button{width:100%;min-height:52px;margin-top:12px;border:0;border-radius:8px;background:var(--ink);color:var(--bg);font:600 14px 'Chakra Petch',sans-serif;text-transform:uppercase;letter-spacing:.12em;cursor:pointer}
.msg{color:var(--red);font-weight:600;margin:12px 0 0}</style></head>
<body><form method="post" action="/api/entrar"><div class="lbl">Hex Records</div><h1>Entrar</h1><p>Escribe la clave del equipo.</p>
<input type="password" name="clave" autocomplete="current-password" aria-label="Clave del equipo" required autofocus>
<button type="submit">Entrar</button>${aviso}</form></body></html>`;
}

export default async function middleware(request) {
  const clave = process.env.EQUIPO_CLAVE;
  const url = new URL(request.url);
  if (LIBRES.test(url.pathname) || (await sesionValida(request, clave))) return seguir();
  if (url.pathname.startsWith('/api/')) {
    return new Response(JSON.stringify({ error: 'sin_sesion' }), { status: 401, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', ...SEGURIDAD } });
  }
  return new Response(pantalla(url.searchParams.has('error'), !clave), {
    status: 401, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store', ...SEGURIDAD },
  });
}
