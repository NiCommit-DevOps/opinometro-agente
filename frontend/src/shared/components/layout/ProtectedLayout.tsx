import { NavLink, Outlet, useLocation } from 'react-router'
import { useAuth, useUsuario } from '@/modules/acceso/hooks/useAuth'
import { BolitaChat } from '@/modules/agente/components/BolitaChat/BolitaChat.view'
import { Marca } from './Marca'

const ENLACES = [
  { a: '/agente', texto: 'Agente' },
  { a: '/aprobaciones', texto: 'Aprobaciones', soloAdmin: true },
  { a: '/casos', texto: 'Casos' },
]

const ENLACE = 'inline-flex min-h-11 items-center hover:text-menta'

/** Marco de las pantallas internas, con la cabecera de la página principal. */
export function ProtectedLayout() {
  const { salir } = useAuth()
  const usuario = useUsuario()
  // La página Agente ya es el chat.
  const conBolita = useLocation().pathname !== '/agente'
  const enlaces = ENLACES.filter((enlace) => !enlace.soloAdmin || usuario.rol === 'ADMIN')

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-10 border-b border-linea bg-fondo/95 backdrop-blur-lg">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-x-6 px-[6%] pt-3 md:h-[100px] md:flex-nowrap md:pt-0">
          <Marca />
          <nav
            aria-label="Principal"
            className="order-last flex w-full justify-between gap-4 text-[13px] text-[#c5cdcc] md:order-none md:w-auto md:gap-[34px]"
          >
            <a href="/#analizar" className={ENLACE}>
              Analizar
            </a>
            {enlaces.map(({ a, texto }) => (
              <NavLink key={a} to={a} className={({ isActive }) => `${ENLACE} ${isActive ? 'text-menta' : ''}`}>
                {texto}
              </NavLink>
            ))}
          </nav>
          <button
            type="button"
            onClick={salir}
            title={`Sesión de ${usuario.nombre}`}
            className="min-h-11 rounded-full border border-linea px-5 text-[13px] transition-colors hover:border-menta"
          >
            Cerrar sesión
          </button>
        </div>
      </header>
      <main className={`flex min-w-0 flex-1 flex-col ${conBolita ? 'pb-28' : ''}`}>
        <Outlet />
      </main>
      {conBolita && <BolitaChat />}
    </div>
  )
}
