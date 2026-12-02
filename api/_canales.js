// Canales de Hex Entertainment. Cada uno tiene su plan, sus registros y su bitácora, separados.
// Para sumar un canal: crea su _plan-<id>.js y agrégalo aquí con un prefijo nuevo. Nunca cambies un prefijo ya usado.

import * as gta6 from './_plan.js';
import * as ia from './_plan-ia.js';
import * as finanzas from './_plan-finanzas.js';

export const NOMBRES = ['Emiliano', 'Fernando', 'Hugo'];

export const CANALES = {
  gta6: { id: 'gta6', nombre: 'GTA 6', prefijo: 'registro/', bitacora: 'gta6/bitacora/', ...gta6 },
  ia: { id: 'ia', nombre: 'Noticias de IA', prefijo: 'ia/registro/', bitacora: 'ia/bitacora/', ...ia },
  finanzas: { id: 'finanzas', nombre: 'Finanzas personales', prefijo: 'finanzas/registro/', bitacora: 'finanzas/bitacora/', ...finanzas },
};

export const canal = (id) => CANALES[id] || CANALES.gta6;
