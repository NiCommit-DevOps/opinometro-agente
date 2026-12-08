import { useEffect, useRef } from 'react'
import { avisarAPagina } from '@/shared/utils/embebido'
import { ListaMensajes } from '../../components/chat/ListaMensajes'
import { Redactor } from '../../components/chat/Redactor'
import { useChat } from '../../hooks/useChat'
import { useResenaRecibida } from './ChatEmbebido'

const ACCION =
  'inline-flex min-h-11 items-center rounded px-2 text-[13px] font-semibold text-tenue transition-colors hover:text-menta disabled:opacity-50'

/** El chat que muestra la bolita en la página principal. */
export function ChatEmbebido() {
  const { mensajes, enviando, empezarDeNuevo } = useChat()
  const lista = useRef<HTMLDivElement>(null)
  useResenaRecibida()

  useEffect(() => {
    if (mensajes.length > 0) lista.current?.scrollTo({ top: lista.current.scrollHeight })
  }, [enviando, mensajes.length])

  return (
    <main
      className="flex h-dvh flex-col bg-panel"
      onKeyDown={(evento) => {
        if (evento.key === 'Escape' && !evento.nativeEvent.isComposing) avisarAPagina('cerrar')
      }}
    >
      <div className="flex items-center gap-1 border-b border-linea py-2 pr-2 pl-5">
        <h1 className="flex-1 text-xl">
          El <em>agente</em>
        </h1>
        {mensajes.length > 0 && (
          <button type="button" disabled={enviando} onClick={() => empezarDeNuevo()} className={ACCION}>
            Nueva
          </button>
        )}
        <a href="#/agente" target="_top" className={ACCION}>
          Ampliar
        </a>
        <button type="button" onClick={() => avisarAPagina('cerrar')} className={ACCION}>
          Cerrar
        </button>
      </div>
      <div ref={lista} className="flex-1 overflow-y-auto overscroll-contain p-5">
        <ListaMensajes />
      </div>
      <div className="border-t border-linea p-5">
        <Redactor />
      </div>
    </main>
  )
}
