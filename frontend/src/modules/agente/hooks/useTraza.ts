import useSWR from 'swr'
import type { Traza } from '../models/ejecucion'
import { obtenerTraza } from '../services/ejecucion'
import { INTERVALO_MS } from './useAprobaciones'

/** Mientras la ejecución no termine, consulta si hay pasos nuevos. */
export const useTraza = (id: string) =>
  useSWR<Traza, unknown>(`/agente/ejecuciones/${id}`, obtenerTraza, {
    refreshInterval: (traza) =>
      traza?.estado === 'EN_PROCESO' || traza?.estado === 'PENDIENTE_APROBACION' ? INTERVALO_MS : 0,
  })
