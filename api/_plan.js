// Plan de tareas del equipo. Aquí se cambian las tareas que se repiten.
//
// Cómo funciona:
// - Cada "papel" es un trabajo que alguien toma y conserva hasta que lo suelta.
// - Cada día, el papel genera sus tareas del día (según "dias") y se las asigna a quien lo tiene.
// - Si nadie tiene el papel ese día, la tarea queda "Por tomar". Nunca se borra.
// - Una tarea solo sale de la lista cuando alguien la marca terminada; entonces pasa al historial.
//
// Reglas para cambiar el plan sin perder nada:
// - No cambies el "id" de un papel ni de una plantilla que ya se usó: con él se guardan los avances.
// - Para dejar de generar una tarea, quítale días o pon "hasta" con la fecha (AAAA-MM-DD).
// - Para empezar una tarea nueva, agrégala con "desde" (AAAA-MM-DD).
//
// dias: 0 domingo, 1 lunes, 2 martes, 3 miércoles, 4 jueves, 5 viernes, 6 sábado.
// tipo: cuentas, grabar, clip, video, junta (define el color en la página).

export const INICIO = '2026-12-02';
export const NOMBRES = ['Emiliano', 'Fernando', 'Hugo'];

export const PAPELES = [
  {
    id: 'reparte', nombre: 'Repartir las tomas', tipo: 'cuentas', lugares: 1, seccion: 'cuentas',
    resumen: 'Cada mañana escoge 2 tomas de la lista de Claude y dice a quién le toca cada una.',
    tareas: [
      { id: 'reparte', titulo: 'Repartir las tomas del día', hora: 'Antes de las 10 a.m.', orden: 10, dias: [3, 4, 5, 6],
        desc: 'Escoge 2 tomas de la lista de Claude y manda en el grupo la hoja sin spoilers.' },
    ],
  },
  {
    id: 'voz', nombre: 'La voz del canal', tipo: 'cuentas', lugares: 1, seccion: 'cuentas',
    resumen: 'Graba la voz del clip diario y la narración del video largo.',
    tareas: [
      { id: 'voz', titulo: 'Grabar la voz del clip', hora: 'Antes de las 10 a.m.', orden: 11, dias: [3, 4, 5, 6],
        desc: 'Guion de 30 a 40 segundos. Súbela a "4 Voces e idiomas" con la fecha en el nombre.' },
      { id: 'narracion', titulo: 'Grabar la narración del video largo', hora: 'Antes de mediodía', orden: 12, dias: [6],
        desc: 'Con el guion que Claude manda el viernes. A "4 Voces e idiomas".' },
    ],
  },
  {
    id: 'grabar', nombre: 'Grabar tomas', tipo: 'grabar', lugares: 2, seccion: 'grabar',
    resumen: 'Una toma al día con la hoja sin spoilers.',
    tareas: [
      { id: 'toma', titulo: 'Grabar tu toma del día', hora: 'Antes de las 4 p.m.', orden: 20, dias: [3, 4, 5, 6],
        desc: 'Súbela a "1 Clips grabados" con la fecha, la toma y tu nombre.' },
    ],
  },
  {
    id: 'clip', nombre: 'Editar el clip vertical', tipo: 'clip', lugares: 1, seccion: 'clip',
    resumen: 'Con la voz del día, menos de 40 segundos y sin marca de agua.',
    tareas: [
      { id: 'clip', titulo: 'Editar el clip vertical', hora: 'Antes de las 7 p.m.', orden: 30, dias: [3, 4, 5, 6],
        desc: 'Déjalo en "2 Clips verticales listos" con la fecha en el nombre.' },
    ],
  },
  {
    id: 'publica', nombre: 'Publicar', tipo: 'cuentas', lugares: 1, seccion: 'cuentas',
    resumen: 'Publica el clip diario en las cuatro redes y el video largo en YouTube.',
    tareas: [
      { id: 'publica', titulo: 'Publicar el clip en las cuatro redes', hora: '8 p.m.', orden: 40, dias: [3, 4, 5, 6],
        desc: 'En este orden: YouTube Shorts, TikTok, Instagram y Facebook. En Instagram, enciende la traducción de voz. Marca cada red en la tarjeta del clip.' },
      { id: 'youtube', titulo: 'Subir el video largo a YouTube', hora: 'Domingo', orden: 41, dias: [0],
        desc: 'En YouTube Studio, "Idiomas": pega el título y la descripción en inglés y portugués (vienen en Clips, en el video largo). Revisa el doblaje automático y liga este video en los Shorts de la semana.' },
    ],
  },
  {
    id: 'tomas', nombre: 'Escoger tomas del video largo', tipo: 'video', lugares: 1, seccion: 'video',
    resumen: 'Revisa "1 Clips grabados" y aparta las que van en el video del domingo.',
    tareas: [
      { id: 'tomas', titulo: 'Escoger las tomas del video largo', hora: 'Viernes', orden: 50, dias: [5],
        desc: 'Revisa "1 Clips grabados" y aparta las que van en el video del domingo.' },
    ],
  },
  {
    id: 'video', nombre: 'Armar el video largo', tipo: 'video', lugares: 1, seccion: 'video',
    resumen: 'Horizontal, con la narración del sábado. Desde la semana 2, de 8 a 10 minutos, y cada domingo una versión de más de 1 minuto para TikTok.',
    tareas: [
      { id: 'video', titulo: 'Armar el video largo', hora: 'Sábado en la noche', orden: 51, dias: [6],
        desc: 'Déjalo en "3 Video largo y portada". Desde la semana 2, de 8 a 10 minutos: suma los clips de la semana, dos o tres cortos y lo que no cupo.' },
      { id: 'tiktok1m', titulo: 'Versión de TikTok de más de 1 minuto', hora: 'Domingo', orden: 53, dias: [0], desde: '2026-12-06',
        desc: 'Vertical, de 60 a 90 segundos, con dos secretos del video largo. TikTok solo paga videos de más de 1 minuto. Súbela y márcala en la tarjeta del video largo.' },
    ],
  },
  {
    id: 'portada', nombre: 'Hacer la portada', tipo: 'video', lugares: 1, seccion: 'video',
    resumen: 'Letras grandes y pocas palabras.',
    tareas: [
      { id: 'portada', titulo: 'Hacer la portada del video largo', hora: 'Sábado', orden: 52, dias: [6],
        desc: 'Va a "3 Video largo y portada".' },
    ],
  },
  {
    id: 'numeros', nombre: 'Llevar los números', tipo: 'junta', lugares: 1, seccion: 'junta',
    resumen: 'Las vistas de cada clip en las cuatro redes, para la junta del jueves.',
    tareas: [
      { id: 'numeros', titulo: 'Llevar los números a la junta', hora: 'Jueves', orden: 60, dias: [4],
        desc: 'Las vistas de cada clip en Shorts, TikTok, Instagram y Facebook. De YouTube Studio: horas del video largo, suscriptores y cuántas vistas llegan por el audio doblado. Anótalo en Registro.' },
    ],
  },
  {
    id: 'ideas', nombre: 'Traer ideas', tipo: 'junta', lugares: 3, seccion: 'junta', soloConDueno: true,
    resumen: 'Un tema para el próximo video largo. Pueden tomarlo los tres.',
    tareas: [
      { id: 'idea', titulo: 'Traer una idea para el video largo', hora: 'Jueves', orden: 61, dias: [4],
        desc: 'Un tema que dé para 8 a 10 minutos.' },
    ],
  },
];

// Tareas de una sola vez. Quedan "Por tomar" hasta que alguien las tome.
export const UNICAS = [
  { id: 'u-cuentas', titulo: 'Abrir las cuentas del canal', tipo: 'cuentas', seccion: 'cuentas', fecha: '2026-12-02', hora: 'Una vez', orden: 1,
    desc: 'TikTok, Instagram, YouTube y Facebook con el mismo nombre, el mismo @ y el mismo correo.' },
];
