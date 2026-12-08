import { agente } from '@/core/api/http-client'
import type { Aprobacion, Decision, ResultadoDecision } from '../models/aprobacion'

export async function listarAprobaciones(): Promise<Aprobacion[]> {
  const { data } = await agente.get<Aprobacion[]>('/agente/aprobaciones')
  return data
}

export async function decidir(id: number, decision: Decision): Promise<ResultadoDecision> {
  const { data } = await agente.post<ResultadoDecision>(`/agente/aprobaciones/${id}/decision`, decision)
  return data
}
