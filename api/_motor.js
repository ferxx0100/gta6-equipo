// Motor del tablero (sirve para los tres canales; cada canal está en _canales.js).
//
// Todo lo que pasa se guarda como un registro nuevo en Vercel Blob y nunca se borra ni se sobrescribe:
// tomar o soltar un papel, tomar o soltar una tarea, y cambiar su estado.
// Con esos registros y el plan (_plan.js) se calcula, en cada consulta, qué tareas hay y de quién son.
// Por eso nada se pierde al cambiar de semana o al editar el plan.

import { put, list } from '@vercel/blob';
import { NOMBRES, canal as elegir } from './_canales.js';

// Cada canal guarda sus registros en su propio prefijo (ver _canales.js). GTA 6 usa 'registro/'.
// Privado salvo que BLOB_ACCESS diga "public": un error en la variable nunca deja los datos abiertos.
export const ACCESO = process.env.BLOB_ACCESS === 'public' ? 'public' : 'private';
const ZONA = 'America/Mexico_City';
export const ESTADOS = ['pendiente', 'en_proceso', 'terminada', 'no_aplica'];
const TIPOS = ['ptomar', 'psoltar', 'tomar', 'soltar', 'estado', 'crear', 'clip', 'mapa', 'foto', 'llegar'];
// Desde el 8 de diciembre de 2026, cada clip también puede llevar (obj = id del clip; la última marca manda; 0 la quita):
// foto: la foto del punto de salida, tomada en el juego por el equipo (valor = el archivo en fotos/<canal>/<clip>/, ver api/foto.js).
// llegar: "Cómo llegar", una nota corta del equipo (valor = el texto en base64url; ver notaLlegar).
export const LLEGAR_MAX = 160;
export function notaLlegar(texto) {
  const t = String(texto || '').replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim();
  // También por bytes: va dentro del nombre del archivo del registro, que tiene un límite de largo.
  return t.length >= 3 && t.length <= LLEGAR_MAX && Buffer.byteLength(t, 'utf8') <= 400 ? t : null;
}
// Ubicación exacta de cada clip en el mapa de GTABase (desde el 7 de diciembre de 2026). obj = id del clip;
// valor = el enlace en base64url, o 0 para quitarlo. La última marca manda y nada se borra.
// Solo se aceptan enlaces del mapa de GTA 6 de GTABase: el de un punto ("Copy link": …/map/#<punto>)
// o el de un lugar sin punto ("Copy link to this spot": …/map/#spot=x,y). También el mapa en otro idioma
// (en español: /es/gta-6/mapa/ o /es/gta-6/map/); se guarda en el idioma en que se pegó, siempre como https://www.gtabase.com/…. index.html revisa lo mismo (mapaError).
const MAPA_RUTAS = /^\/((?:(?:es|pt|de|fr|it)\/)?gta-6\/map|(?:es|pt)\/gta-6\/mapa|de\/gta-6\/karte|fr\/gta-6\/carte|it\/gta-6\/mappa)\/?$/;
export function enlaceMapa(texto) {
  const t = String(texto || '').trim();
  if (!t || t.length > 300) return null;
  let u;
  try { u = new URL(t); } catch { return null; }
  if (!['https:', 'http:'].includes(u.protocol) || !['www.gtabase.com', 'gtabase.com'].includes(u.hostname)) return null;
  const ruta = MAPA_RUTAS.exec(u.pathname);
  if (!ruta || u.username || u.password || u.port) return null;
  // Sin # no es un lugar exacto (sería el mapa entero o una categoría).
  if (!/^#[A-Za-z0-9=,._-]{1,200}$/.test(u.hash)) return null;
  const q = /^\?feature=[a-z0-9-]{1,80}$/.test(u.search) ? u.search : '';
  return 'https://www.gtabase.com/' + ruta[1] + '/' + q + u.hash;
}
// Marcas de los clips (GTA 6). obj = id del clip.
// Desde el 4 de diciembre de 2026 cada etapa se marca sola: valor = <etapa>-si | <etapa>-no. La última marca de cada etapa manda.
// Etapas: grabado, drive (el archivo final en Drive) y una por plataforma (shorts, tiktok, reels, facebook, youtube).
// Marcas viejas (antes de las etapas): pendiente | grabado | subido. "subido" era "ya está en las cuatro redes".
export const ESTADOS_CLIP = ['pendiente', 'grabado', 'subido'];
export const ETAPAS_CLIP = ['grabado', 'drive', 'shorts', 'tiktok', 'reels', 'facebook', 'youtube'];
const VIEJAS = { grabado: ['grabado'], subido: ['grabado', 'drive', 'shorts', 'tiktok', 'reels', 'facebook'] };
export function marcaClip(valor) {
  if (ESTADOS_CLIP.includes(valor)) return { vieja: valor };
  const m = /^([a-z]+)-(si|no)$/.exec(valor || '');
  return m && ETAPAS_CLIP.includes(m[1]) ? { etapa: m[1], hecho: m[2] === 'si' } : null;
}
// Id de un clip: minúsculas, números y guiones. Nunca un nombre que ya tienen todos los objetos de JavaScript
// ("constructor", "toString"…): con uno así el cálculo fallaba y, como nada se borra, el tablero quedaba roto para siempre.
export const idClipValido = (x) => /^[a-z0-9][a-z0-9-]{1,40}$/.test(String(x || '')) && !(String(x) in Object.prototype);
const DIA_MS = 86400000;
// Claude (con su propia clave, en /api/estado) solo puede marcar etapas de clips; al hacerlo también cierra tareas del día.
const DE_CLAUDE = ['clip', 'estado'];
const CERRADAS = ['terminada', 'no_aplica'];
const PASOS_CLIP = ['voz', 'grabar', 'clip', 'publica'];
// Los pasos del clip del día son estas plantillas, cada una en su papel. Las demás tareas de esos papeles
// (la narración del sábado, la versión larga de TikTok, los cortos o la guía) no son pasos del clip.
const PASOS = { voz: 'voz', toma: 'grabar', clip: 'clip', publica: 'publica' };
export const esPasoClip = (t) => !!t.plantilla && PASOS[t.plantilla] === t.papel;

// Marca una etapa de un clip (o una marca vieja) y cierra las tareas de ese día que ya quedaron atrás.
// grabado → tomas; drive → tomas y edición; una red → voz, tomas y edición; con completo (todas sus redes) → también publicar.
export async function marcarClip(k, c, cid, valor, quien, completo) {
  const m = marcaClip(valor);
  if (!idClipValido(cid) || !m) return false;
  const antes = c.clips[cid] && m.etapa ? c.clips[cid].etapas[m.etapa] : null;
  if (!m.etapa || !antes || antes.hecho !== m.hecho) await escribirRegistro(k, 'clip', cid, quien, valor);
  const dia = cid.match(/^d-(\d{4}-\d{2}-\d{2})$/);
  let cierra = [];
  if (m.vieja === 'grabado' || m.etapa === 'grabado') cierra = ['grabar'];
  else if (m.vieja === 'subido') cierra = PASOS_CLIP;
  else if (m.etapa === 'drive') cierra = ['grabar', 'clip'];
  else if (m.etapa) cierra = completo === true ? PASOS_CLIP : ['voz', 'grabar', 'clip'];
  if (dia && (m.hecho || m.vieja) && cierra.length) {
    for (const t of c.tareas) {
      if (t.fecha === dia[1] && cierra.includes(t.papel) && esPasoClip(t) && !CERRADAS.includes(t.estado)) await escribirRegistro(k, 'estado', t.id, quien, 'terminada');
    }
  }
  return true;
}

export function fechaMX(ms) {
  return new Intl.DateTimeFormat('en-CA', { timeZone: ZONA, year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(ms));
}
const finDelDia = (f) => Date.parse(f + 'T23:59:59.999-06:00');
const diaSemana = (f) => new Date(f + 'T12:00:00-06:00').getUTCDay();
const sumaDia = (f) => fechaMX(Date.parse(f + 'T12:00:00-06:00') + DIA_MS);

// ---------- registros ----------

export async function leerRegistros(c = elegir()) {
  const PREFIJO = c.prefijo;
  const out = [];
  let cursor;
  do {
    const r = await list({ prefix: PREFIJO, cursor, limit: 1000 });
    for (const b of r.blobs) {
      const nombre = b.pathname.slice(PREFIJO.length).replace(/\.txt$/, '');
      const [marca, tipo, obj, quien, valor] = nombre.split('~');
      const ts = Number((marca || '').split('-')[0]);
      // Un registro con un obj como "constructor" se ignora (ver idClipValido).
      if (!ts || !TIPOS.includes(tipo) || !obj || obj in Object.prototype || !(NOMBRES.includes(quien) || (quien === 'Claude' && DE_CLAUDE.includes(tipo)))) continue;
      out.push({ marca, ts, tipo, obj, quien, valor: valor || '' });
    }
    cursor = r.hasMore ? r.cursor : undefined;
  } while (cursor);
  out.sort((a, b) => (a.marca < b.marca ? -1 : a.marca > b.marca ? 1 : 0));
  return out;
}

export async function escribirRegistro(c, tipo, obj, quien, valor = '-') {
  const PREFIJO = c.prefijo;
  const ts = String(Date.now()).padStart(13, '0');
  const azar = Math.random().toString(36).slice(2, 8);
  const ruta = `${PREFIJO}${ts}-${azar}~${tipo}~${obj}~${quien}~${valor}.txt`;
  await put(ruta, `${tipo} ${obj} ${quien} ${valor}`, {
    access: ACCESO, addRandomSuffix: false, allowOverwrite: false, contentType: 'text/plain',
  });
}

// ---------- cálculo ----------

// Dueños de cada papel en el momento "hasta" (en orden de llegada, sin pasar de los lugares).
function duenosEn(PAPELES, registros, hasta) {
  const d = {};
  for (const p of PAPELES) d[p.id] = [];
  for (const r of registros) {
    if (r.ts > hasta) break;
    const p = PAPELES.find((x) => x.id === r.obj);
    if (!p) continue;
    const lista = d[p.id];
    if (r.tipo === 'ptomar' && !lista.includes(r.quien) && lista.length < p.lugares) lista.push(r.quien);
    if (r.tipo === 'psoltar') d[p.id] = lista.filter((n) => n !== r.quien);
  }
  return d;
}

// Todas las tareas que el plan generó desde INICIO hasta hoy.
function generar(c, registros, ahora) {
  const { INICIO, PAPELES, UNICAS } = c;
  const hoy = fechaMX(ahora);
  const papeles = registros.filter((r) => r.tipo === 'ptomar' || r.tipo === 'psoltar');
  const tareas = [];
  for (const u of UNICAS) {
    // vence (opcional): el último día de su plazo; antes no sale atrasada. hasta (opcional): si su fecha es posterior, no sale.
    if (u.fecha <= hoy && !(u.hasta && u.fecha > u.hasta)) tareas.push({ id: u.id, titulo: u.titulo, desc: u.desc, tipo: u.tipo, seccion: u.seccion, fecha: u.fecha, vence: u.vence, hora: u.hora, orden: u.orden, papel: '', dueno: null });
  }
  // Tareas que escribió alguien del equipo ("Nueva tarea"). valor = M|L + '.' + título en base64url.
  for (const r of registros) {
    if (r.tipo !== 'crear') continue;
    const [modo, b64] = String(r.valor).split('.');
    let titulo = '';
    try { titulo = Buffer.from(b64 || '', 'base64url').toString('utf8'); } catch { titulo = ''; }
    if (!titulo) continue;
    tareas.push({ id: r.obj, titulo, desc: '', tipo: 'nota', seccion: '', fecha: fechaMX(r.ts), hora: 'Agregada por ' + r.quien, orden: 5, papel: '', dueno: modo === 'M' ? r.quien : null });
  }
  for (let f = INICIO; f <= hoy; f = sumaDia(f)) {
    const corte = f === hoy ? ahora : finDelDia(f);
    const duenos = duenosEn(PAPELES, papeles, corte);
    const dia = diaSemana(f);
    for (const p of PAPELES) {
      for (const t of p.tareas) {
        if (!t.dias.includes(dia)) continue;
        // fechas (opcional): la tarea solo sale en esos días exactos (por ejemplo, cada 15 días o cuatro domingos).
        if (t.fechas && !t.fechas.includes(f)) continue;
        if (t.desde && f < t.desde) continue;
        if (t.hasta && f > t.hasta) continue;
        const ds = duenos[p.id];
        // Papeles de varios lugares: "Grabar" siempre genera sus 2 tomas; "Traer ideas" solo una por dueño.
        const cuantas = p.soloConDueno ? Math.max(ds.length, 1) : p.lugares;
        for (let i = 0; i < cuantas; i++) {
          tareas.push({
            id: `${f}.${t.id}.${i + 1}`, titulo: t.titulo, desc: t.desc, tipo: p.tipo, seccion: p.seccion,
            fecha: f, hora: t.hora, orden: t.orden, papel: p.id, plantilla: t.id, dueno: ds[i] || null,
          });
        }
      }
    }
  }
  return tareas;
}

export function calcular(c, registros, ahora = Date.now()) {
  const { PAPELES } = c;
  const hoy = fechaMX(ahora);
  const tareas = generar(c, registros, ahora);
  const porId = new Map(tareas.map((t) => [t.id, t]));
  for (const t of tareas) { t.estado = 'pendiente'; t.marco = null; t.cuando = null; }
  for (const r of registros) {
    const t = porId.get(r.obj);
    if (!t) continue;
    if (r.tipo === 'tomar') t.dueno = r.quien;
    if (r.tipo === 'soltar' && t.dueno === r.quien) t.dueno = null;
    if (r.tipo === 'estado' && ESTADOS.includes(r.valor)) { t.estado = r.valor; t.marco = r.quien; t.cuando = r.ts; }
  }
  for (const t of tareas) t.atrasada = (t.vence || t.fecha) < hoy && (t.estado === 'pendiente' || t.estado === 'en_proceso');
  const duenos = duenosEn(PAPELES, registros.filter((r) => r.tipo === 'ptomar' || r.tipo === 'psoltar'), ahora);
  // Los días de cada papel son los de sus tareas de cada semana; las de fechas exactas (la guía, los directos) no cuentan,
  // salvo en un papel que solo tiene de esas. Esas van aparte, en "extras", con las fechas que faltan.
  const diasDe = (p) => {
    const fijas = p.tareas.filter((t) => !t.fechas);
    return [...new Set((fijas.length ? fijas : p.tareas).flatMap((t) => t.dias))];
  };
  const extrasDe = (p) => p.tareas.filter((t) => t.fechas).map((t) => ({
    titulo: t.titulo,
    fechas: t.fechas.filter((f) => f >= hoy && (!t.desde || f >= t.desde) && (!t.hasta || f <= t.hasta)).sort(),
  })).filter((x) => x.fechas.length);
  const papeles = PAPELES.map((p) => ({
    id: p.id, nombre: p.nombre, tipo: p.tipo, seccion: p.seccion, lugares: p.lugares, resumen: p.resumen,
    duenos: duenos[p.id],
    dias: diasDe(p),
    extras: extrasDe(p),
  }));
  const clips = Object.create(null);
  for (const r of registros) {
    if (r.tipo !== 'clip') continue;
    const m = marcaClip(r.valor);
    if (!m) continue;
    const c = (clips[r.obj] ||= { etapas: {} });
    const pon = (e, hecho) => { c.etapas[e] = { hecho, quien: r.quien, ts: r.ts }; };
    if (m.etapa) pon(m.etapa, m.hecho);
    else if (m.vieja === 'pendiente') for (const e of Object.keys(c.etapas)) pon(e, false);
    else for (const e of VIEJAS[m.vieja]) pon(e, true);
  }
  const mapas = Object.create(null);
  for (const r of registros) {
    if (r.tipo !== 'mapa') continue;
    if (r.valor === '0') { delete mapas[r.obj]; continue; }
    let url = null;
    try { url = enlaceMapa(Buffer.from(r.valor, 'base64url').toString('utf8')); } catch { url = null; }
    if (url) mapas[r.obj] = { url, quien: r.quien, ts: r.ts };
  }
  const fotos = Object.create(null), llegar = Object.create(null);
  for (const r of registros) {
    if (r.tipo === 'foto') {
      if (r.valor === '0') delete fotos[r.obj];
      else if (/^\d{13}-[a-z0-9]{6}$/.test(r.valor)) fotos[r.obj] = { f: r.valor, quien: r.quien, ts: r.ts };
    } else if (r.tipo === 'llegar') {
      if (r.valor === '0') { delete llegar[r.obj]; continue; }
      let t = null;
      try { t = notaLlegar(Buffer.from(r.valor, 'base64url').toString('utf8')); } catch { t = null; }
      if (t) llegar[r.obj] = { texto: t, quien: r.quien, ts: r.ts };
    }
  }
  return { hoy, tareas, papeles, clips, mapas, fotos, llegar };
}

export { NOMBRES };
