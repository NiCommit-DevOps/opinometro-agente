import { Navigate, Outlet } from 'react-router'
import { Button } from '@/shared/components/ui/Button'
import { embebido } from '@/shared/utils/embebido'
import { Loader } from '@/shared/components/ui/Loader'
import { useAuth } from '../hooks/useAuth'
import { PANTALLA_INICIAL, type Rol } from '../models/usuario'

/**
 * Exige iniciar sesión y, si se indica, un rol.
 * Solo evita mostrar la pantalla: quien protege los datos es el servidor.
 */
export function ProtectedRoute({ rol }: { rol?: Rol }) {
  const { sesion, reintentar, salir } = useAuth()

  switch (sesion.tipo) {
    case 'cargando':
      return (
        <div className="grid min-h-dvh place-items-center">
          <Loader texto="Recuperando tu sesión…" />
        </div>
      )
    case 'sin_conexion':
      return (
        <div className="grid min-h-dvh place-content-center justify-items-center gap-4 p-6 text-center">
          <p role="alert">{sesion.mensaje}</p>
          <div className="flex gap-3">
            <Button onClick={reintentar}>Reintentar</Button>
            <Button variante="secundario" onClick={salir}>
              Cerrar sesión
            </Button>
          </div>
        </div>
      )
    case 'cerrada':
      return <Navigate to="/login" replace />
    case 'iniciada':
      return rol && sesion.usuario.rol !== rol ? <RedirigirAlInicio /> : <Outlet />
  }
}

/** Lleva a la pantalla inicial del rol o, sin sesión, al login. */
export function RedirigirAlInicio() {
  const { sesion } = useAuth()
  if (sesion.tipo !== 'iniciada') return <Navigate to="/login" replace />
  return <Navigate to={embebido ? '/chat' : PANTALLA_INICIAL[sesion.usuario.rol]} replace />
}
