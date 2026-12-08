import { backend } from '@/core/api/http-client'
import type { EstadoServicio, Prediccion } from '../models/prediccion'

export async function obtenerEstado(): Promise<EstadoServicio> {
  const { data } = await backend.get<EstadoServicio>('/status')
  return data
}

export async function predecir(texto: string): Promise<Prediccion> {
  const { data } = await backend.post<Prediccion>('/predict', { texto })
  return data
}
