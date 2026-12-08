import { createContext, useContext } from 'react'
import type { Usuario } from '../models/usuario'

export type EstadoSesion =
  | { tipo: 'cargando' }
  | { tipo: 'sin_conexion'; mensaje: string }
  | { tipo: 'cerrada'; aviso?: string }
  | { tipo: 'iniciada'; usuario: Usuario }

export interface Auth {
  sesion: EstadoSesion
  ingresar: (correo: string, contrasena: string) => Promise<void>
  salir: () => void
  reintentar: () => void
}

export const AuthContext = createContext<Auth | null>(null)

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth debe usarse dentro de AuthProvider.')
  return auth
}

/** Solo para pantallas protegidas: allí siempre hay un usuario. */
export function useUsuario(): Usuario {
  const { sesion } = useAuth()
  if (sesion.tipo !== 'iniciada') throw new Error('useUsuario requiere una sesión iniciada.')
  return sesion.usuario
}
