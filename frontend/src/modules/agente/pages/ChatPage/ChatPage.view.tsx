import { EncabezadoPagina } from '@/shared/components/layout/EncabezadoPagina'
import { Button } from '@/shared/components/ui/Button'
import { ListaMensajes } from '../../components/chat/ListaMensajes'
import { Redactor } from '../../components/chat/Redactor'
import { useChatPage } from './ChatPage'

export function ChatPage() {
  const { vacio, enviando, empezarDeNuevo } = useChatPage()

  return (
    <section className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col gap-8 px-[6%] pt-12 md:pt-16">
      <EncabezadoPagina antetitulo="Agente" titulo="¿A quién" enfasis="respondemos?">
        {!vacio && (
          <Button variante="secundario" disabled={enviando} onClick={() => empezarDeNuevo()}>
            Nueva conversación
          </Button>
        )}
      </EncabezadoPagina>
      <div className="flex-1 pb-6">
        <ListaMensajes />
      </div>
      <div className="sticky bottom-0 rounded-t-xl border border-b-0 border-linea bg-[#11191d] p-5">
        <Redactor />
      </div>
    </section>
  )
}
