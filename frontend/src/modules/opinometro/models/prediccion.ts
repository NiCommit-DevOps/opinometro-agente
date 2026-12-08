import type { Clasificacion } from '@/shared/utils/clasificacion'

export interface Prediccion extends Clasificacion {
  /** Distinto de «real» si falta el modelo entrenado: el resultado es inventado. */
  modo: string
}

export interface EstadoServicio {
  modo: string
}

export const LARGO_MAXIMO = 2000
