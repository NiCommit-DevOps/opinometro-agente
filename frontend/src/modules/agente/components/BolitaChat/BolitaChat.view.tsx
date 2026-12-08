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
        className="fixed right-4 bottom-[22px] z-20 grid h-[60px] w-[66px] -rotate-6 place-items-center rounded-[31%] bg-linear-135 from-[#b0ffe9] via-[#58bca7] via-70% to-[#2f8274] text-fondo shadow-[inset_2px_2px_6px_#ffffff5c,inset_-5px_-5px_10px_#0004,0_10px_26px_#0008] transition-transform after:absolute after:right-2.5 after:-bottom-2 after:h-[17px] after:w-[18px] after:bg-[#4aa392] after:[clip-path:polygon(0_0,100%_0,100%_100%)] hover:scale-105 active:scale-95 md:right-6 md:bottom-[30px]"
      >
        {chat.enviando && !abierto ? <Loader /> : <Carita />}
      </button>

      {abierto && (
        <section
          ref={chat.panel}
          tabIndex={-1}
          aria-label="Chat con el agente"
          onKeyDown={chat.alPresionarTecla}
          onClick={chat.alHacerClic}
          className="fixed inset-0 z-30 flex flex-col bg-panel md:inset-auto md:right-6 md:bottom-28 md:h-[min(40rem,calc(100dvh-8rem))] md:w-[26rem] md:rounded-xl md:border md:border-linea"
        >
          <div className="flex items-center gap-1 border-b border-linea py-1 pr-2 pl-4">
            <h2 className="flex-1 text-xl">
              El <em>agente</em>
            </h2>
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

/** La carita de la portada. */
function Carita() {
  return (
    <span aria-hidden="true" className="flex flex-col items-center gap-1">
      <span className="flex gap-4">
        <span className="h-2 w-[5px] rounded-full bg-[#144139]" />
        <span className="h-2 w-[5px] rounded-full bg-[#144139]" />
      </span>
      <span className="h-[11px] w-5 rounded-b-full border-[3px] border-t-0 border-[#164c40]" />
    </span>
  )
}
