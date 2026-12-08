import { Link, NavLink, Outlet, useLocation } from 'react-router'
import { useAuth, useUsuario } from '@/modules/acceso/hooks/useAuth'
import { NOMBRE_ROL } from '@/modules/acceso/models/usuario'
import { BolitaChat } from '@/modules/agente/components/BolitaChat/BolitaChat.view'

const ENLACES = [
  { a: '/agente', texto: 'Agente' },
  { a: '/analisis', texto: 'Análisis' },
  { a: '/aprobaciones', texto: 'Aprobaciones', soloAdmin: true },
  { a: '/casos', texto: 'Casos' },
]

/** Marco de las pantallas internas: menú a la izquierda o, en el celular, arriba. */
export function ProtectedLayout() {
  const { salir } = useAuth()
  const usuario = useUsuario()
  // La página Agente ya es el chat.
  const conBolita = useLocation().pathname !== '/agente'
  const enlaces = ENLACES.filter((enlace) => !enlace.soloAdmin || usuario.rol === 'ADMIN')

  return (
    <div className="flex min-h-dvh flex-col md:flex-row">
      <header className="flex flex-wrap items-center justify-between border-b border-linea bg-panel md:sticky md:top-0 md:h-dvh md:w-56 md:shrink-0 md:flex-col md:flex-nowrap md:items-stretch md:border-r md:border-b-0">
        <Link to="/" className="flex items-center gap-2 px-5 py-3 text-lg font-extrabold md:py-6">
          <img src="/favicon.svg" alt="" className="size-7" />
          Opinómetro
        </Link>
        <nav
          aria-label="Principal"
          className="order-last flex w-full gap-1 overflow-x-auto px-3 pb-3 md:order-none md:flex-1 md:flex-col"
        >
          {enlaces.map(({ a, texto }) => (
            <NavLink
              key={a}
              to={a}
              className={({ isActive }) =>
                `flex min-h-11 shrink-0 items-center rounded-lg px-3 text-sm font-semibold transition-colors ${
                  isActive ? 'bg-relieve text-menta' : 'text-tenue hover:text-tinta'
                }`
              }
            >
              {texto}
            </NavLink>
          ))}
        </nav>
        <div className="flex items-center gap-3 px-5 md:flex-col md:items-start md:gap-1 md:border-t md:border-linea md:py-4">
          <div className="hidden text-sm md:block">
            <p className="font-semibold break-words">{usuario.nombre}</p>
            {usuario.nombre !== NOMBRE_ROL[usuario.rol] && (
              <p className="text-tenue">{NOMBRE_ROL[usuario.rol]}</p>
            )}
          </div>
          <button type="button" onClick={salir} className="min-h-11 text-sm font-semibold text-tenue hover:text-tinta">
            Cerrar sesión
          </button>
        </div>
      </header>
      <main className={`flex min-w-0 flex-1 flex-col ${conBolita ? 'pb-24' : ''}`}>
        <Outlet />
      </main>
      {conBolita && <BolitaChat />}
    </div>
  )
}
