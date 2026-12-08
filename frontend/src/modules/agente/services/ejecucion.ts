import { agente } from '@/core/api/http-client'
import type { Traza } from '../models/ejecucion'

export async function obtenerTraza(ruta: string): Promise<Traza> {
  const { data } = await agente.get<Traza>(ruta)
  return data
}
