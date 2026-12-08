import { Button } from '@/shared/components/ui/Button'
import { ListaMensajes } from '../../components/chat/ListaMensajes'
import { Redactor } from '../../components/chat/Redactor'
import { useChatPage } from './ChatPage'

export function ChatPage() {
  const { vacio, enviando, empezarDeNuevo } = useChatPage()

  return (
    <section className="mx-auto flex w-full max-w-3xl flex-1 flex-col px-4 md:px-8">
      <div className="flex flex-wrap items-center justify-between gap-3 py-5">
        <h1 className="text-2xl font-bold">Agente</h1>
        {!vacio && (
          <Button variante="secundario" disabled={enviando} onClick={() => empezarDeNuevo()}>
            Nueva conversación
          </Button>
        )}
      </div>
      <div className="flex-1 pb-6">
        <ListaMensajes />
      </div>
      <div className="sticky bottom-0 border-t border-linea bg-fondo py-4">
        <Redactor />
      </div>
    </section>
  )
}
