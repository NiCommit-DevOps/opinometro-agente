import { Outlet } from 'react-router'
import { Button } from '@/shared/components/ui/Button'
import { Loader } from '@/shared/components/ui/Loader'
import { useAuth } from '../hooks/useAuth'

/** Muestra las pantallas cuando la sesión está lista. */
export function ProtectedRoute() {
  const { sesion, reintentar } = useAuth()

  switch (sesion.tipo) {
    case 'cargando':
      return (
        <div className="grid min-h-dvh place-items-center">
          <Loader texto="Conectando…" />
        </div>
      )
    case 'sin_conexion':
      return (
        <div className="grid min-h-dvh place-content-center justify-items-center gap-4 p-6 text-center">
          <p role="alert">{sesion.mensaje}</p>
          <Button onClick={reintentar}>Reintentar</Button>
        </div>
      )
    case 'iniciada':
      return <Outlet />
  }
}
