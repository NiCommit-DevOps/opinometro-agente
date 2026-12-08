import { createContext, useContext } from 'react'

export type EstadoSesion = { tipo: 'cargando' } | { tipo: 'sin_conexion'; mensaje: string } | { tipo: 'iniciada' }

export interface Auth {
  sesion: EstadoSesion
  reintentar: () => void
}

export const AuthContext = createContext<Auth | null>(null)

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth debe usarse dentro de AuthProvider.')
  return auth
}
