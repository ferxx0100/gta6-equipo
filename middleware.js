// Protege todo el sitio con la clave del equipo (variable EQUIPO_CLAVE en Vercel).
// Sin sesión: las páginas muestran la pantalla de entrada y /api responde 401.

export const config = { matcher: ['/((?!api/entrar).*)'] };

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
<meta name="robots" content="noindex,nofollow"><title>Equipo Canal GTA 6</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap">
<style>:root{color-scheme:light dark;--bg:light-dark(#fff,#0f1115);--ink:light-dark(#121417,#eef0f3);--mut:light-dark(#5b616a,#a3a9b2);--line:light-dark(#c9ced4,#3d434c);--blue:light-dark(#257de0,#5aa2f0);--red:light-dark(#c8382c,#ef6b5f)}
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--bg);color:var(--ink);font:16px/1.5 Inter,system-ui,sans-serif;padding:24px 16px}
form{width:min(100%,380px);border:1.5px solid var(--ink);border-radius:18px;padding:26px 22px}
.lbl{font:800 12px Inter,sans-serif;text-transform:uppercase;letter-spacing:.16em;color:var(--blue)}
h1{font:800 30px/1.05 Inter,sans-serif;text-transform:uppercase;margin:10px 0 6px}p{color:var(--mut);margin:0 0 18px}
input{width:100%;min-height:52px;border:1.5px solid var(--line);border-radius:12px;padding:0 14px;font:600 17px Inter,sans-serif;background:transparent;color:var(--ink)}
input:focus{outline:3px solid var(--blue);outline-offset:1px;border-color:var(--blue)}
button{width:100%;min-height:52px;margin-top:12px;border:0;border-radius:12px;background:var(--blue);color:#fff;font:800 13px Inter,sans-serif;text-transform:uppercase;letter-spacing:.14em;cursor:pointer}
.msg{color:var(--red);font-weight:600;margin:12px 0 0}</style></head>
<body><form method="post" action="/api/entrar"><div class="lbl">Hex Entertainment</div><h1>Entrar</h1><p>Escribe la clave del equipo.</p>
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
