import useSWR from 'swr'
import type { Aprobacion } from '../models/aprobacion'
import { listarAprobaciones } from '../services/aprobacion'

/** Cada cuánto se consulta si hay novedades. */
export const INTERVALO_MS = 5000

export const useAprobaciones = () =>
  useSWR<Aprobacion[], unknown>('/agente/aprobaciones', listarAprobaciones, { refreshInterval: INTERVALO_MS })
