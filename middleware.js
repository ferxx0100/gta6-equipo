// Protege todo el sitio con la clave del equipo (variable EQUIPO_CLAVE en Vercel).
// Sin sesión: las páginas muestran la pantalla de entrada y /api responde 401.

// /api/estado se protege solo: acepta la sesión del equipo o la clave de Claude (ver api/estado.js).
// /api/version es pública: solo dice el commit publicado (ver api/version.js).
export const config = { matcher: ['/((?!api/entrar|api/estado|api/version).*)'] };

async function huella(clave) {
  const datos = new TextEncoder().encode('gta6-equipo:' + String(clave).trim());
  const h = await crypto.subtle.digest('SHA-256', datos);
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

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
  if (clave) {
    const m = (request.headers.get('cookie') || '').match(/(?:^|;\s*)gta6=([a-f0-9]{64})/);
    if (m && m[1] === (await huella(clave))) return seguir();
  }
  if (url.pathname.startsWith('/api/')) {
    return new Response(JSON.stringify({ error: 'sin_sesion' }), { status: 401, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
  }
  return new Response(pantalla(url.searchParams.has('error'), !clave), {
    status: 401, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' },
  });
}
