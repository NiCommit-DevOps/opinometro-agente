import type { Clasificacion } from '@/shared/utils/clasificacion'
import type { Estado } from './mensaje'

export const DESCUENTO_MINIMO = 5
export const DESCUENTO_MAXIMO = 20

/** Una propuesta pendiente: qué quiere hacer el agente y por qué. */
export interface Aprobacion {
  id: number
  caso_id: number
  ejecucion_id: number
  accion: { nombre: string; entrada: { porcentaje: number; motivo: string } }
  contexto: Clasificacion & { resena: string; razon: string }
}

export type TipoDecision = 'aprobar' | 'corregir' | 'rechazar'

export interface Decision {
  decision: TipoDecision
  /** Solo al corregir. */
  porcentaje?: number
  /** Obligatorio, salvo al aprobar. */
  motivo?: string
}

export interface ResultadoDecision {
  porcentaje_aplicado: number | null
  ejecucion_id: number
  estado: Estado
  respuesta: string
}
