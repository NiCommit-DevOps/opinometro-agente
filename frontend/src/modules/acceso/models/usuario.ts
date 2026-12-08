export type Rol = 'ADMIN' | 'RECEPCIONISTA'

export interface Usuario {
  id: number
  nombre: string
  correo: string
  rol: Rol
}

export const NOMBRE_ROL: Record<Rol, string> = {
  ADMIN: 'Administrador',
  RECEPCIONISTA: 'Recepcionista',
}

/** Pantalla a la que llega cada rol al iniciar sesión. */
export const PANTALLA_INICIAL: Record<Rol, string> = {
  ADMIN: '/aprobaciones',
  RECEPCIONISTA: '/agente',
}
