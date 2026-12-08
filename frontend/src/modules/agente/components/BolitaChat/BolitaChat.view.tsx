import { Link } from 'react-router'
import { Loader } from '@/shared/components/ui/Loader'
import { ListaMensajes } from '../chat/ListaMensajes'
import { Redactor } from '../chat/Redactor'
import { useBolitaChat } from './BolitaChat'

const ACCION =
  'inline-flex min-h-11 items-center rounded-lg px-2 text-sm font-semibold text-tenue transition-colors hover:text-tinta disabled:opacity-50'

/** Botón flotante que abre el chat sin salir de la pantalla. Comparte la conversación con la página Agente. */
export function BolitaChat() {
  const chat = useBolitaChat()
  const { abierto } = chat

  return (
    <>
      <button
        ref={chat.bolita}
        type="button"
        aria-label={abierto ? 'Cerrar el chat' : 'Abrir el chat con el agente'}
        aria-expanded={abierto}
        onClick={chat.alternar}
        className="fixed right-4 bottom-4 z-20 grid size-14 place-items-center rounded-full bg-menta text-fondo transition-transform hover:scale-105 active:scale-95 md:right-6 md:bottom-6"
      >
        {chat.enviando && !abierto ? <Loader /> : <Icono cerrar={abierto} />}
      </button>

      {abierto && (
        <section
          ref={chat.panel}
          tabIndex={-1}
          aria-label="Chat con el agente"
          onKeyDown={chat.alPresionarTecla}
          onClick={chat.alHacerClic}
          className="fixed inset-0 z-30 flex flex-col bg-panel md:inset-auto md:right-6 md:bottom-24 md:h-[min(40rem,calc(100dvh-8rem))] md:w-[26rem] md:rounded-xl md:border md:border-linea"
        >
          <div className="flex items-center gap-1 border-b border-linea py-1 pr-2 pl-4">
            <h2 className="flex-1 font-bold">Agente</h2>
            {!chat.vacio && (
              <button type="button" disabled={chat.enviando} onClick={() => chat.empezarDeNuevo()} className={ACCION}>
                Nueva
              </button>
            )}
            <Link to="/agente" className={ACCION}>
              Ampliar
            </Link>
            <button type="button" onClick={chat.cerrar} className={ACCION}>
              Cerrar
            </button>
          </div>
          <div ref={chat.lista} className="flex-1 overflow-y-auto overscroll-contain p-4">
            <ListaMensajes />
          </div>
          <div className="border-t border-linea p-4">
            <Redactor />
          </div>
        </section>
      )}
    </>
  )
}

function Icono({ cerrar }: { cerrar: boolean }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="size-6"
    >
      <path
        d={cerrar ? 'M6 6l12 12M18 6L6 18' : 'M21 12a8 8 0 0 1-8 8H4l2.3-3.1A8 8 0 1 1 21 12ZM9 12h.01M13 12h.01M17 12h.01'}
      />
    </svg>
  )
}
