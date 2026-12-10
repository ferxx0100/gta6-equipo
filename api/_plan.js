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
// - Para una tarea que solo sale en días exactos (cada 15 días, cuatro domingos), agrégale "fechas" con esos días;
//   "dias" se deja con el día de la semana que les toca.
// - Tareas de una sola vez (UNICAS): "vence" es el último día de su plazo (antes no sale atrasada). "hasta" solo sirve
//   antes de que salgan: si su fecha es posterior a "hasta", no salen. Una que ya salió se cierra con "No aplica".
// - Los pasos del clip del día son solo las plantillas voz, toma, clip y publica (ver PASOS en _motor.js).
//   Las demás tareas de esos papeles (narración, cortos, guía) no cambian el estado del clip.
//
// dias: 0 domingo, 1 lunes, 2 martes, 3 miércoles, 4 jueves, 5 viernes, 6 sábado.
// tipo: cuentas, grabar, clip, video, junta (define el color en la página).

export const INICIO = '2026-12-02';
export const NOMBRES = ['Emiliano', 'Fernando', 'Hugo'];

export const PAPELES = [
  {
    id: 'reparte', nombre: 'Repartir las tomas', tipo: 'cuentas', lugares: 1, seccion: 'cuentas',
    resumen: 'Cada mañana revisa en Hoy que las 2 tomas del día tengan dueño y lo confirma en el grupo.',
    tareas: [
      { id: 'reparte', titulo: 'Repartir las tomas del día', hora: 'Antes de las 10 a.m.', orden: 10, dias: [3, 4, 5, 6],
        desc: 'Revisa en Hoy que las 2 tomas tengan dueño: la toma 1 es lo principal y la 2, el contexto. Si falta alguien, avísale o tómala. En el grupo solo se confirma.' },
    ],
  },
  {
    id: 'voz', nombre: 'La voz del canal', tipo: 'cuentas', lugares: 1, seccion: 'cuentas',
    resumen: 'Graba la voz del clip diario, la narración del video largo y, cada 15 días desde enero, la de la guía.',
    tareas: [
      { id: 'voz', titulo: 'Grabar la voz del clip', hora: 'Antes de las 10 a.m.', orden: 11, dias: [3, 4, 5, 6],
        desc: 'Guion de 30 a 40 segundos. Del 12 de diciembre al 2 de enero, jueves y sábado, el guion trae dos frases más (60 a 70 segundos) para la versión de TikTok de más de 1 minuto. Súbela a "4 Voces e idiomas" con la fecha en el nombre.' },
      { id: 'narracion', titulo: 'Grabar la narración del video largo', hora: 'Antes de mediodía', orden: 12, dias: [6],
        desc: 'Con el guion que Claude manda el viernes. A "4 Voces e idiomas".' },
      { id: 'gnarra', titulo: 'Grabar la narración de la guía', hora: 'Sábado', orden: 13, dias: [6],
        fechas: ['2027-01-09', '2027-01-23', '2027-02-06', '2027-02-20'],
        desc: 'La guía de búsqueda sale el miércoles a la 1 p.m. Su guion está en Clips, en "Guía de búsqueda", desde el martes de la semana anterior. A "4 Voces e idiomas", con "guía" y la fecha en el nombre.' },
    ],
  },
  {
    id: 'grabar', nombre: 'Grabar tomas', tipo: 'grabar', lugares: 2, seccion: 'grabar',
    resumen: 'Una toma al día con la hoja sin spoilers y, cada 15 días desde enero, las tomas de la guía (los lunes).',
    tareas: [
      { id: 'toma', titulo: 'Grabar tu toma del día', hora: 'Antes de las 4 p.m.', orden: 20, dias: [3, 4, 5, 6],
        desc: 'Hoy te dice tu toma, a dónde ir y con qué nombre subirla a "1 Clips grabados".' },
      { id: 'gtomas', titulo: 'Grabar las tomas de la guía', hora: 'Lunes, antes del armado', orden: 21, dias: [1],
        fechas: ['2027-01-11', '2027-01-25', '2027-02-08', '2027-02-22'],
        desc: 'Las tomas que pide el guion de la guía (está en Clips, en "Guía de búsqueda", desde el martes de la semana anterior). Repártanlas entre los dos. A "1 Clips grabados", con "guía" en el nombre.' },
    ],
  },
  {
    id: 'clip', nombre: 'Editar el clip vertical', tipo: 'clip', lugares: 1, seccion: 'clip',
    resumen: 'Con la voz del día, menos de 40 segundos y sin marca de agua. Del 12 de diciembre al 2 de enero, jueves y sábado, también la versión de TikTok de 61 a 75 segundos.',
    tareas: [
      { id: 'clip', titulo: 'Editar el clip vertical', hora: 'Antes de las 7 p.m.', orden: 30, dias: [3, 4, 5, 6],
        desc: 'Déjalo en "2 Clips verticales listos" con la fecha en el nombre. Sin texto en español quemado: en pantalla solo "GTA 6", el lugar y números; los subtítulos son los automáticos de cada red.' },
      { id: 'tiktok75', titulo: 'Versión de TikTok de 61 a 75 segundos', hora: 'Antes de las 7 p.m.', orden: 31, dias: [4, 6], desde: '2026-12-12', hasta: '2027-01-02',
        desc: 'Prueba de duración. Con la voz larga del día (60 a 70 segundos) saca dos cortes: uno de 35 segundos para Shorts, Instagram y Facebook, y otro de 61 a 75 para TikTok. Lo que pasa del minuto es otro secreto o más explicación, nunca relleno. Los dos van a "2 Clips verticales listos".' },
    ],
  },
  {
    id: 'publica', nombre: 'Publicar', tipo: 'cuentas', lugares: 1, seccion: 'cuentas',
    resumen: 'Publica el clip diario en las cuatro redes, el video largo en YouTube, los cortos programados y, desde enero, la guía.',
    tareas: [
      { id: 'publica', titulo: 'Publicar el clip en las cuatro redes', hora: '8 p.m.', orden: 40, dias: [3, 4, 5, 6],
        desc: 'En este orden: YouTube Shorts, TikTok, Instagram y Facebook. En Instagram, enciende la traducción de voz. Del 12 de diciembre al 2 de enero, jueves y sábado, en TikTok va la versión de 61 a 75 segundos. TikTok no tiene permisos: si no eres el dueño de la cuenta, déjale el archivo listo y avísale en el grupo. Marca cada red en Hoy al subirla; TikTok lo marca quien lo sube. Cuando ya están tus redes, toca Terminar.' },
      { id: 'youtube', titulo: 'Subir el video largo a YouTube', hora: 'Domingo 1 p.m.', orden: 41, dias: [0],
        desc: 'A la 1 p.m. En YouTube Studio, "Idiomas": pega el título y la descripción en inglés y portugués (vienen en Clips, en el video largo); los capítulos van en la descripción. Si Studio lo ofrece, agrega subtítulos en inglés. Revisa qué doblajes salieron y liga este video en los Shorts de la semana. Después sube el mismo video a Facebook y marca las dos redes en la tarjeta del video largo.' },
      { id: 'pcortos', titulo: 'Programar los 3 cortos', hora: 'Sábado', orden: 42, dias: [6], desde: '2026-12-12',
        desc: 'Para domingo, lunes y martes a las 2 p.m., en Shorts, TikTok, Instagram y Facebook. En Shorts, liga el video largo en "Video relacionado". TikTok no tiene permisos: si no eres el dueño de la cuenta, avísale en el grupo qué 3 cortos van, para que él los programe en TikTok a las mismas horas. Marca cada red en la tarjeta del corto (Clips, Cortos); TikTok lo marca quien lo programa.' },
      { id: 'gsube', titulo: 'Subir la guía a YouTube', hora: 'Miércoles 1 p.m.', orden: 43, dias: [3],
        fechas: ['2027-01-13', '2027-01-27', '2027-02-10', '2027-02-24'],
        desc: 'Igual que el video del domingo: en "Idiomas", el título y la descripción en inglés y portugués, y los capítulos en la descripción. Márcala en su tarjeta, en Clips.' },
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
    resumen: 'Horizontal, con la narración del sábado. Desde la semana 2, de 8 a 10 minutos, y cada domingo una versión de más de 1 minuto para TikTok. Desde enero, cada 15 días, también la guía de búsqueda (los martes).',
    tareas: [
      { id: 'video', titulo: 'Armar el video largo', hora: 'Sábado en la noche', orden: 51, dias: [6],
        desc: 'Déjalo en "3 Video largo y portada". Desde la semana 2, de 8 a 10 minutos: suma los clips de la semana, dos o tres cortos y lo que no cupo.' },
      { id: 'tiktok1m', titulo: 'Versión de TikTok de más de 1 minuto', hora: 'Domingo, antes de las 7 p.m.', orden: 53, dias: [0], desde: '2026-12-06',
        desc: 'Vertical, de 60 a 90 segundos, con dos secretos del video largo. TikTok solo paga videos de más de 1 minuto. Déjala en "2 Clips verticales listos" antes de las 7 p.m. y, si no eres el dueño de la cuenta de TikTok, avísale en el grupo: él la sube a las 8 p.m. (TikTok no tiene permisos) y la marca en la tarjeta del video largo.' },
      { id: 'garma', titulo: 'Armar la guía de búsqueda', hora: 'Martes', orden: 55, dias: [2],
        fechas: ['2027-01-12', '2027-01-26', '2027-02-09', '2027-02-23'],
        desc: 'De 8 a 12 minutos, horizontal y con capítulos: "dónde está…", "cómo conseguir…" o "todos los secretos de [zona]". Con la narración del sábado y las tomas del lunes. Déjala en "3 Video largo y portada" con "guía" en el nombre.' },
    ],
  },
  {
    id: 'portada', nombre: 'Hacer la portada', tipo: 'video', lugares: 1, seccion: 'video',
    resumen: 'Sin palabras en español: lugares, números y flechas. Desde enero, cada 15 días, también la portada de la guía (los martes).',
    tareas: [
      { id: 'portada', titulo: 'Hacer la portada del video largo', hora: 'Sábado', orden: 52, dias: [6],
        desc: 'Sin palabras en español: solo lugares (en el juego ya están en inglés), números y flechas, para que sirva también a quien ve en inglés. Va a "3 Video largo y portada".' },
      { id: 'gportada', titulo: 'Hacer la portada de la guía', hora: 'Martes', orden: 56, dias: [2],
        fechas: ['2027-01-12', '2027-01-26', '2027-02-09', '2027-02-23'],
        desc: 'Igual que la del domingo: sin palabras en español. Va a "3 Video largo y portada", con "guía" en el nombre.' },
    ],
  },
  {
    id: 'numeros', nombre: 'Llevar los números', tipo: 'junta', lugares: 1, seccion: 'junta',
    resumen: 'Los números de cada red para la junta del jueves: vistas, horas, países, idiomas y la carga del equipo.',
    tareas: [
      { id: 'numeros', titulo: 'Llevar los números a la junta', hora: 'Jueves', orden: 60, dias: [4],
        desc: 'Las vistas de cada clip en Shorts, TikTok, Instagram y Facebook. De YouTube Studio: horas de video largo de la semana y acumuladas, duración media, suscriptores, vistas y horas por país (México, resto de Latinoamérica, EE. UU., España y Brasil) y por pista de audio, y cuántas vistas del largo llegan desde Shorts. De TikTok: seguidores, vistas de 30 días y qué parte llega de México y de EE. UU. De Instagram: vistas por idioma. Y qué parte de las tareas quedó sin dueño o atrasada. Anótalo en Registro.' },
    ],
  },
  {
    id: 'ideas', nombre: 'Traer ideas', tipo: 'junta', lugares: 3, seccion: 'junta', soloConDueno: true,
    resumen: 'Un tema para el próximo video largo. Pueden tomarlo los tres.',
    tareas: [
      { id: 'idea', titulo: 'Traer una idea para el video largo', hora: 'Jueves', orden: 61, dias: [4],
        desc: 'Un tema que dé para 8 a 10 minutos y que se busque en México y en EE. UU.: revísalo en Google Trends con "Búsqueda de YouTube" y en el autocompletar de YouTube.' },
    ],
  },
  // Papeles nuevos de la estrategia del 4 de diciembre de 2026 (guía "Dónde se sube y qué paga").
  {
    id: 'cortos', nombre: 'Cortos de solo texto', tipo: 'clip', lugares: 1, seccion: 'cortos',
    resumen: 'Tres cortos del banco por semana, cada uno con su toma y su texto. Salen domingo, lunes y martes a las 2 p.m.',
    tareas: [
      { id: 'cortos', titulo: 'Grabar y editar los 3 cortos de la semana', hora: 'Viernes', orden: 35, dias: [5], desde: '2026-12-11',
        desc: 'Escoge 3 de Clips, Cortos, que no se hayan subido. Cada uno con su propia toma y su propio texto en pantalla: nunca el mismo archivo con otro texto. De 10 a 30 segundos, sin marca de agua. Déjalos en "2 Clips verticales listos" con "corto" en el nombre y márcalos "En Drive" en su tarjeta.' },
    ],
  },
  {
    id: 'directo', nombre: 'Directo de prueba', tipo: 'grabar', lugares: 1, seccion: 'directo',
    resumen: 'Cuatro directos de 2 horas en YouTube: domingos 20 y 27 de diciembre, 3 y 10 de enero, de 7 a 9 p.m. Sirven si sus horas cuentan para cobrar.',
    tareas: [
      { id: 'directo', titulo: 'Directo de prueba en YouTube', hora: 'Domingo, 7 a 9 p.m.', orden: 26, dias: [0],
        fechas: ['2026-12-20', '2026-12-27', '2027-01-03', '2027-01-10'],
        desc: 'Desde la consola a YouTube: exploración y caza de secretos, sin misiones de la historia, con la radio en cero y sin matar civiles. La repetición queda pública. Si no eres Fernando, entra con tu propia cuenta de Google con permiso en el canal, nunca con su contraseña. A los 7 días, anota en Registro los espectadores promedio y las horas.' },
    ],
  },
  {
    id: 'ingles', nombre: 'Prueba de TikTok en inglés', tipo: 'cuentas', lugares: 1, seccion: 'ingles',
    resumen: 'Del 11 al 31 de enero, 5 cortos por semana en una cuenta de TikTok en inglés, para saber si una cuenta de México llega a EE. UU. Se decide el jueves 4 de febrero.',
    tareas: [
      { id: 'en-programa', titulo: 'Programar los cortos en inglés de la semana', hora: 'Domingo', orden: 44, dias: [0],
        fechas: ['2027-01-10', '2027-01-17', '2027-01-24'],
        desc: 'Cinco cortos del banco con el texto en inglés que escribe Claude, de lunes a viernes a las 8 p.m. (9 p.m. en Nueva York). Desde la cuenta de la prueba, con internet de México y sin VPN.' },
      { id: 'en-numeros', titulo: 'Anotar los números de la prueba en inglés', hora: 'Jueves', orden: 62, dias: [4],
        fechas: ['2027-01-14', '2027-01-21', '2027-01-28', '2027-02-04'],
        desc: 'De cada video con más de 72 horas: vistas, porcentaje de "Para ti", porcentaje de EE. UU. y seguidores nuevos. Anótalo en Registro. El jueves 4 de febrero se decide con la regla de "Dónde se sube y qué paga".' },
    ],
  },
];

// Tareas de una sola vez. Quedan "Por tomar" hasta que alguien las tome.
export const UNICAS = [
  { id: 'u-cuentas', titulo: 'Abrir las cuentas del canal', tipo: 'cuentas', seccion: 'cuentas', fecha: '2026-12-02', hora: 'Una vez', orden: 1,
    desc: 'TikTok, Instagram, YouTube y Facebook con el mismo nombre, el mismo @ y el mismo correo.' },
  // Estrategia del 4 de diciembre de 2026: lo que se comprueba antes de la junta del jueves 10, y las mediciones.
  { id: 'u-directos', titulo: 'Activar los directos y verificar el canal', tipo: 'cuentas', seccion: 'cuentas', fecha: '2026-12-04', hora: 'Una vez, hoy', orden: 2,
    desc: 'En YouTube Studio: verifica el canal con el teléfono (también abre los videos de más de 15 minutos) y pide los directos, que tardan 24 horas. Da permisos en Studio y en Meta Business Suite a Emiliano y Hugo, sin compartir contraseñas.' },
  { id: 'u-revisar', titulo: 'Revisar doblaje, Meta AI y región de las cuentas', tipo: 'cuentas', seccion: 'cuentas', fecha: '2026-12-06', vence: '2026-12-10', hora: 'Antes de la junta del jueves 10', orden: 3,
    desc: 'En Studio: si aparece el doblaje automático y a qué idiomas dobló el video del domingo. En Instagram: qué idiomas da Meta AI desde el español. Que el país del canal sea México, que TikTok sea cuenta personal y que ninguna cuenta salga con otra región. Traduce al inglés el nombre y la descripción del canal. Anota todo en Registro.' },
  { id: 'u-cobra', titulo: 'Decidir quién cobra', tipo: 'junta', seccion: 'junta', fecha: '2026-12-10', hora: 'Junta del jueves 10', orden: 4,
    desc: 'Un titular mayor de 18 años, con RFC, e.firma y banco a su nombre: será dueño de AdSense y de la cuenta de TikTok. Acuerdo escrito de cómo se reparte entre los tres y de quién es el canal. Antes del primer pago, consultar a un contador por el IVA.' },
  { id: 'u-k1', titulo: 'Medir la competencia por idioma', tipo: 'junta', seccion: 'junta', fecha: '2026-12-14', vence: '2026-12-20', hora: 'Esta semana, unos 40 minutos', orden: 6,
    desc: 'En YouTube, en una ventana de incógnito y con el filtro "Esta semana", busca "gta 6 secrets" con la ubicación en EE. UU. y "gta 6 secretos" con la ubicación en México (en el menú de YouTube, no con VPN). De los primeros 40, anota vistas, días desde que se subió y suscriptores, y pásalo a Claude. Claude saca k: la mediana de vistas por día de los canales con menos de 10,000 suscriptores en inglés, entre la de español (al menos 10 videos por idioma). Cuando Claude te dé k, anótalo en Registro como Decisión (Claude no puede escribir en Registro).' },
  { id: 'u-tiktok-en', titulo: 'Abrir la cuenta de TikTok en inglés (prueba)', tipo: 'cuentas', seccion: 'cuentas', fecha: '2027-01-04', vence: '2027-01-10', hora: 'A más tardar el domingo 10, antes de programar los cortos en inglés', orden: 7,
    desc: 'Cuenta personal nueva, con SIM e internet de México y sin VPN; la app en inglés. Apaga "Sugerir tu cuenta a otros" y no la promuevas desde la cuenta en español. Es solo para medir de qué país llegan las vistas.' },
  { id: 'u-k2', titulo: 'Medir otra vez la competencia por idioma', tipo: 'junta', seccion: 'junta', fecha: '2027-02-22', vence: '2027-02-24', hora: 'A más tardar el miércoles 24, unos 40 minutos (k para la junta del jueves 25)', orden: 6,
    desc: 'Igual que en diciembre: "gta 6 secrets" con la ubicación en EE. UU. y "gta 6 secretos" con la ubicación en México, filtro "Esta semana", los primeros 40. Pásalo a Claude y anota el k que te dé en Registro como Decisión. Con los dos k se decide el jueves 25.' },
];
