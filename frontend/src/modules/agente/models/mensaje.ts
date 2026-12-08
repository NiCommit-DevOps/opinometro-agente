import type { Clasificacion } from '@/shared/utils/clasificacion'

export type Estado =
  | 'EN_PROCESO'
  | 'RESPONDIDO'
  | 'FALTA_INFORMACION'
  | 'FUERA_DE_ALCANCE'
  | 'REVISION_HUMANA'
  | 'PENDIENTE_APROBACION'
  | 'ERROR_PREDICCION'
  | 'ERROR_AGENTE'

export type Ruta = 'resenas' | 'consultas' | 'general' | 'fuera_de_alcance'

export const NOMBRE_RUTA: Record<Ruta, string> = {
  resenas: 'Reseñas',
  consultas: 'Consultas',
  general: 'General',
  fuera_de_alcance: 'Fuera de alcance',
}

export const LARGO_MAXIMO = 2500

export interface Mensaje {
  role: 'user' | 'assistant'
  content: string
}

export interface Conversacion {
  id: number
  historial: Mensaje[]
  clasificacion: Clasificacion | null
  caso_id: number | null
}

/** Cómo se atendió un mensaje. */
export interface Atencion {
  ejecucion_id: number
  estado: Estado
  ruta: Ruta | null
}

export interface RespuestaAgente extends Atencion {
  conversacion_id: number
  respuesta: string
  clasificacion: Clasificacion | null
  caso_id: number | null
}
