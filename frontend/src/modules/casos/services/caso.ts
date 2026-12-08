import { backend } from '@/core/api/http-client'
import type { Caso, CasoDetalle } from '../models/caso'

export async function listarCasos(): Promise<Caso[]> {
  const { data } = await backend.get<Caso[]>('/casos')
  return data
}

export async function obtenerCaso(ruta: string): Promise<CasoDetalle> {
  const { data } = await backend.get<CasoDetalle>(ruta)
  return data
}
