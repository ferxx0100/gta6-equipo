import { put, list, del } from '@vercel/blob';

// Cambia esto cada semana: las tareas nuevas empiezan sin nombres.
// Todas las tareas de personas se escogen; solo las de Claude son fijas (salen solas).
const WEEK = 'Semana 1 · 1 al 7 de diciembre';
const PREFIX = 'semana-1/';
const NAMES = ['Emiliano', 'Fernando', 'Hugo'];
const ACCESS = process.env.BLOB_ACCESS === 'private' ? 'private' : 'public';

const TASKS = [
  { id: 't01', title: 'Grabar las tomas del día', when: 'Miércoles a sábado', desc: 'Una toma al día con la hoja sin spoilers. Súbela a "1 Clips grabados" antes de las 4 p.m.', slots: 2, page: 'grabar' },
  { id: 't02', title: 'Editar el clip vertical diario', when: 'Miércoles a sábado', desc: 'Con la voz del día, menos de 40 segundos y sin marca de agua. En Drive antes de las 7 p.m.', slots: 1, page: 'clip' },
  { id: 't03', title: 'Escoger las mejores tomas para el video largo', when: 'Miércoles a viernes', desc: 'Revisa "1 Clips grabados" y aparta las que van en el video del domingo.', slots: 1, page: 'video' },
  { id: 't04', title: 'Armar el video largo', when: 'Sábado', desc: 'Horizontal, de 3 a 5 minutos, con la narración del sábado. En Drive el sábado en la noche.', slots: 1, page: 'video' },
  { id: 't05', title: 'Hacer la portada del video largo', when: 'Sábado', desc: 'Letras grandes y pocas palabras. Va a "3 Video largo y portada".', slots: 1, page: 'video' },
  { id: 't06', title: 'Traer una idea para el próximo video largo', when: 'Para la junta del jueves', desc: 'Un tema que dé para 3 a 5 minutos. Pueden apuntarse los tres.', slots: 3, page: 'junta' },
  { id: 'f01', title: 'Abrir y manejar las cuentas', when: 'Una vez, al arrancar', desc: 'TikTok, Instagram, YouTube y Facebook con el mismo nombre y el mismo correo.', slots: 1, page: 'cuentas' },
  { id: 'f02', title: 'Repartir las tomas en el grupo', when: 'Antes de las 10 a.m.', desc: 'Escoge 2 tomas de la lista de Claude y di a quién le toca cada una.', slots: 1, page: 'cuentas' },
  { id: 'f03', title: 'Grabar la voz del clip y la narración del video largo', when: 'Diario y sábado', desc: 'La voz del clip antes de las 10 a.m.; la narración el sábado antes de mediodía.', slots: 1, page: 'cuentas' },
  { id: 'f04', title: 'Publicar en las redes y subir el video a YouTube', when: '8 p.m. y domingo', desc: 'Con la traducción de Instagram y el doblaje de YouTube encendidos.', slots: 1, page: 'cuentas' },
  { id: 'f05', title: 'Llevar los números a la junta', when: 'Jueves', desc: 'Las vistas de cada clip en las cuatro redes.', slots: 1, page: 'junta' },
  { id: 'c01', title: 'Lista y hoja del día', when: '7 a.m.', desc: '', fixed: 'Claude', page: 'equipo' },
  { id: 'c02', title: 'Guion del video largo', when: 'Viernes', desc: '', fixed: 'Claude', page: 'equipo' },
  { id: 'c03', title: 'Plan de la semana', when: 'Martes', desc: '', fixed: 'Claude', page: 'equipo' },
];

async function takersMap() {
  const map = {};
  let cursor;
  do {
    const r = await list({ prefix: PREFIX, cursor, limit: 1000 });
    for (const b of r.blobs) {
      const parts = b.pathname.slice(PREFIX.length).split('/');
      if (parts.length !== 2) continue;
      const name = parts[1].replace(/\.txt$/, '');
      if (!NAMES.includes(name)) continue;
      (map[parts[0]] ||= []).push({ name, at: new Date(b.uploadedAt).getTime(), url: b.url });
    }
    cursor = r.hasMore ? r.cursor : undefined;
  } while (cursor);
  return map;
}

function state(map) {
  return {
    week: WEEK,
    names: NAMES,
    tasks: TASKS.map((t) => ({
      ...t,
      slots: t.fixed ? 1 : t.slots,
      fixed: t.fixed || '',
      takers: t.fixed ? [t.fixed] : (map[t.id] || []).sort((a, b) => a.at - b.at).map((x) => x.name),
    })),
  };
}

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (!process.env.BLOB_READ_WRITE_TOKEN) {
    return res.status(503).json({ error: 'sin_almacen', ...state({}) });
  }
  try {
    if (req.method === 'GET') return res.status(200).json(state(await takersMap()));
    if (req.method === 'POST') {
      let body = req.body;
      if (typeof body === 'string') { try { body = JSON.parse(body); } catch { body = {}; } }
      const { taskId, name, action } = body || {};
      const task = TASKS.find((t) => t.id === taskId);
      if (!task || task.fixed || !NAMES.includes(name) || !['take', 'drop'].includes(action)) {
        return res.status(400).json({ error: 'datos' });
      }
      const map = await takersMap();
      const cur = map[taskId] || [];
      if (action === 'take') {
        if (!cur.some((x) => x.name === name)) {
          if (cur.length >= task.slots) return res.status(409).json({ error: 'lleno', ...state(map) });
          await put(`${PREFIX}${taskId}/${name}.txt`, name, {
            access: ACCESS, addRandomSuffix: false, allowOverwrite: true, contentType: 'text/plain',
          });
        }
      } else {
        const mine = cur.filter((x) => x.name === name).map((x) => x.url);
        if (mine.length) await del(mine);
      }
      return res.status(200).json(state(await takersMap()));
    }
    res.setHeader('Allow', 'GET, POST');
    return res.status(405).json({ error: 'metodo' });
  } catch (e) {
    console.error(e);
    return res.status(500).json({ error: 'servidor' });
  }
}
