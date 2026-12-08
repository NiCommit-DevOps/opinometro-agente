import { agente } from '@/core/api/http-client'
import type { Conversacion, RespuestaAgente } from '../models/mensaje'

export async function enviarMensaje(conversacionId: number | null, mensaje: string): Promise<RespuestaAgente> {
  const { data } = await agente.post<RespuestaAgente>('/agente/mensajes', {
    conversacion_id: conversacionId,
    mensaje,
  })
  return data
}

export const rutaConversacion = (id: number) => `/agente/conversaciones/${id}`

export async function obtenerConversacion(ruta: string): Promise<Conversacion> {
  const { data } = await agente.get<Conversacion>(ruta)
  return data
}
