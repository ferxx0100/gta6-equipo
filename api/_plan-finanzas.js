// Plan del canal de Finanzas personales. Mismas reglas que _plan.js.
// Ritmo propuesto: tres clips a la semana (lunes, miércoles y viernes) y un video largo cada sábado.
// Empieza el lunes 7 de diciembre; antes solo corren las tareas de arranque.

export const INICIO = '2026-12-07';

export const PAPELES = [
  {
    id: 'fuentes', nombre: 'Revisar datos y cifras', tipo: 'fuentes', lugares: 1, seccion: '',
    resumen: 'Revisa tasas, cifras y fuentes del guion antes de grabar. Nada de recomendaciones de inversión.',
    tareas: [
      { id: 'fuentes', titulo: 'Revisar las cifras del guion', hora: 'Antes de mediodía', orden: 10, dias: [1, 3, 5],
        desc: 'Que cada número tenga fuente oficial (Banxico, CONDUSEF, SAT, el banco). Si no, se quita.' },
    ],
  },
  {
    id: 'voz', nombre: 'La voz del canal', tipo: 'cuentas', lugares: 1, seccion: '',
    resumen: 'Graba la voz de los clips y del video largo, o la genera con ElevenLabs.',
    tareas: [
      { id: 'voz', titulo: 'Grabar la voz del clip', hora: 'Antes de las 2 p.m.', orden: 11, dias: [1, 3, 5],
        desc: 'Guion de 40 a 60 segundos. Súbela a Drive con la fecha en el nombre.' },
      { id: 'voz-largo', titulo: 'Grabar la voz del video largo', hora: 'Sábado antes de mediodía', orden: 12, dias: [6],
        desc: 'Con el guion que Claude manda el viernes.' },
    ],
  },
  {
    id: 'clip', nombre: 'Editar el clip', tipo: 'clip', lugares: 1, seccion: '',
    resumen: 'Clip vertical con la voz, cifras en pantalla y subtítulos grandes.',
    tareas: [
      { id: 'clip', titulo: 'Editar el clip', hora: 'Antes de las 7 p.m.', orden: 20, dias: [1, 3, 5],
        desc: 'Menos de 60 segundos. Cada cifra con su fuente en pantalla.' },
    ],
  },
  {
    id: 'publica', nombre: 'Publicar', tipo: 'cuentas', lugares: 1, seccion: '',
    resumen: 'Publica los clips y el video largo.',
    tareas: [
      { id: 'publica', titulo: 'Publicar el clip en las redes', hora: '8 p.m.', orden: 30, dias: [1, 3, 5],
        desc: 'Con la fuente en la descripción. Anótalo en Registro.' },
      { id: 'youtube', titulo: 'Subir el video largo a YouTube', hora: 'Domingo', orden: 31, dias: [0],
        desc: 'Anótalo en Registro.' },
    ],
  },
  {
    id: 'largo', nombre: 'Armar el video largo', tipo: 'video', lugares: 1, seccion: '',
    resumen: 'Video horizontal de 6 a 10 minutos sobre un tema práctico.',
    tareas: [
      { id: 'largo', titulo: 'Armar el video largo', hora: 'Sábado en la noche', orden: 40, dias: [6],
        desc: 'Con la voz del sábado. Va a Drive.' },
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
  { id: 'u-nombre', titulo: 'Escoger el nombre del canal de finanzas', tipo: 'junta', seccion: '', fecha: '2026-12-02', hora: 'Antes del lunes 7', orden: 1,
    desc: 'Revisa que el @ esté libre en YouTube, TikTok, Instagram y Facebook.' },
  { id: 'u-cuentas', titulo: 'Abrir las cuentas del canal de finanzas', tipo: 'cuentas', seccion: '', fecha: '2026-12-02', hora: 'Antes del lunes 7', orden: 2,
    desc: 'Mismo nombre, mismo @, misma foto y un correo solo para el canal.' },
  { id: 'u-temas', titulo: 'Escoger los primeros 10 temas', tipo: 'junta', seccion: '', fecha: '2026-12-02', hora: 'Antes del lunes 7', orden: 3,
    desc: 'Temas prácticos para México: ahorro, tarjetas, aguinaldo, buró de crédito. Claude propone una lista.' },
];
