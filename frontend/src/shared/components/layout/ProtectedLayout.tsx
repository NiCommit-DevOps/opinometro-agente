import { Link, NavLink, Outlet } from 'react-router'

const ENLACES = [
  { a: '/agente', texto: 'Agente' },
  { a: '/analisis', texto: 'Análisis' },
  { a: '/aprobaciones', texto: 'Aprobaciones' },
  { a: '/casos', texto: 'Casos' },
]

/** Marco de las pantallas internas: menú a la izquierda o, en el celular, arriba. */
export function ProtectedLayout() {
  return (
    <div className="flex min-h-dvh flex-col md:flex-row">
      <header className="border-b border-linea bg-panel md:sticky md:top-0 md:h-dvh md:w-56 md:shrink-0 md:border-r md:border-b-0">
        <Link to="/" className="flex items-center gap-2 px-5 pt-4 pb-2 text-lg font-extrabold md:py-6">
          <img src="/favicon.svg" alt="" className="size-7" />
          Opinómetro
        </Link>
        <nav aria-label="Principal" className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col">
          {ENLACES.map(({ a, texto }) => (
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
      </header>
      <main className="min-w-0 flex-1">
        <Outlet />
      </main>
    </div>
  )
}
