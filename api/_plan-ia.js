// Plan del canal de Noticias de IA. Mismas reglas que _plan.js (no cambiar ids ya usados; usar desde/hasta).
// Ritmo propuesto: una noticia corta de lunes a viernes y un resumen semanal el sábado.

export const INICIO = '2026-12-03';

export const PAPELES = [
  {
    id: 'fuentes', nombre: 'Verificar la noticia', tipo: 'fuentes', lugares: 1, seccion: '',
    resumen: 'Confirma con la fuente original que la noticia del día es cierta antes de grabar.',
    tareas: [
      { id: 'fuentes', titulo: 'Verificar la noticia del día', hora: 'Antes de las 11 a.m.', orden: 10, dias: [1, 2, 3, 4, 5],
        desc: 'Abre la fuente original que cita el guion de Claude. Si no se puede confirmar, no se publica.' },
    ],
  },
  {
    id: 'voz', nombre: 'La voz del canal', tipo: 'cuentas', lugares: 1, seccion: '',
    resumen: 'Graba la voz del clip diario y del resumen semanal, o la genera con ElevenLabs.',
    tareas: [
      { id: 'voz', titulo: 'Grabar la voz de la noticia', hora: 'Antes de mediodía', orden: 11, dias: [1, 2, 3, 4, 5],
        desc: 'Guion de 30 a 45 segundos. Súbela a Drive con la fecha en el nombre.' },
      { id: 'voz-semana', titulo: 'Grabar la voz del resumen semanal', hora: 'Sábado antes de mediodía', orden: 12, dias: [6],
        desc: 'Con el guion que Claude manda el viernes.' },
    ],
  },
  {
    id: 'clip', nombre: 'Editar el clip', tipo: 'clip', lugares: 1, seccion: '',
    resumen: 'Clip vertical con la voz, fragmentos cortos citados y subtítulos grandes.',
    tareas: [
      { id: 'clip', titulo: 'Editar el clip de la noticia', hora: 'Antes de las 5 p.m.', orden: 20, dias: [1, 2, 3, 4, 5],
        desc: 'Menos de 45 segundos. Fragmentos de video ajeno solo de unos segundos y con la fuente en pantalla.' },
    ],
  },
  {
    id: 'publica', nombre: 'Publicar', tipo: 'cuentas', lugares: 1, seccion: '',
    resumen: 'Publica el clip diario en las redes y el resumen semanal en YouTube.',
    tareas: [
      { id: 'publica', titulo: 'Publicar la noticia en las redes', hora: '6 p.m.', orden: 30, dias: [1, 2, 3, 4, 5],
        desc: 'Con la fuente en la descripción. Anótalo en Registro.' },
      { id: 'youtube', titulo: 'Subir el resumen semanal a YouTube', hora: 'Domingo', orden: 31, dias: [0],
        desc: 'Anótalo en Registro.' },
    ],
  },
  {
    id: 'semana', nombre: 'Armar el resumen semanal', tipo: 'video', lugares: 1, seccion: '',
    resumen: 'Video horizontal de 5 a 8 minutos con las noticias de la semana.',
    tareas: [
      { id: 'semana', titulo: 'Armar el resumen semanal', hora: 'Sábado en la noche', orden: 40, dias: [6],
        desc: 'Con la voz del sábado y los clips de la semana.' },
    ],
  },
  {
    id: 'numeros', nombre: 'Llevar los números', tipo: 'junta', lugares: 1, seccion: '',
    resumen: 'Anota en Registro las vistas y seguidores de la semana.',
    tareas: [
      { id: 'numeros', titulo: 'Anotar los números de la semana', hora: 'Viernes', orden: 50, dias: [5],
        desc: 'Vistas por clip y seguidores en cada red. Van en Registro, tipo "Números".' },
    ],
  },
];

export const UNICAS = [
  { id: 'u-nombre', titulo: 'Escoger el nombre del canal de IA', tipo: 'junta', seccion: '', fecha: '2026-12-02', hora: 'Lo antes posible', orden: 1,
    desc: 'Revisa que el @ esté libre en YouTube, TikTok, Instagram y Facebook.' },
  { id: 'u-cuentas', titulo: 'Abrir las cuentas del canal de IA', tipo: 'cuentas', seccion: '', fecha: '2026-12-02', hora: 'Antes del jueves 4', orden: 2,
    desc: 'Mismo nombre, mismo @, misma foto y un correo solo para el canal.' },
  { id: 'u-huang', titulo: 'Preparar la cobertura de la entrevista de Jensen Huang', tipo: 'fuentes', seccion: '', fecha: '2026-12-03', hora: 'Jueves 4', orden: 3,
    desc: 'Confirmar fecha, hora y canal oficial donde sale. Cuando salga, Claude saca las frases clave y el guion en español. Clips de comentario, no la entrevista resubida.' },
  { id: 'u-herramientas', titulo: 'Decidir plan de Claude, de ElevenLabs y la herramienta de edición', tipo: 'junta', seccion: '', fecha: '2026-12-02', hora: 'Después de 2 semanas de registro', orden: 4,
    desc: 'Con lo anotado en Registro (tipo "Uso de herramientas"): cuántos guiones, minutos de voz y videos sacamos por semana.' },
];
