import { backend } from '@/core/api/http-client'

/** Pide un token al backend. No hace falta iniciar sesión. */
export async function abrirSesion(): Promise<string> {
  const { data } = await backend.post<{ token: string }>('/auth/sesion')
  return data.token
}
