import { backend } from '@/core/api/http-client'
import type { Usuario } from '../models/usuario'

interface RespuestaLogin {
  token: string
  usuario: Usuario
}

export async function iniciarSesion(correo: string, contrasena: string): Promise<RespuestaLogin> {
  const { data } = await backend.post<RespuestaLogin>('/auth/login', { correo, contrasena })
  return data
}

/** Datos del usuario dueño del token guardado. */
export async function obtenerMiUsuario(): Promise<Usuario> {
  const { data } = await backend.get<Usuario>('/auth/yo')
  return data
}
