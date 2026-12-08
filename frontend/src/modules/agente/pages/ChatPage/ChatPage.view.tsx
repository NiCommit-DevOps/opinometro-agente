import { Button } from '@/shared/components/ui/Button'
import { Loader } from '@/shared/components/ui/Loader'
import { Textarea } from '@/shared/components/ui/Textarea'
import { LARGO_MAXIMO } from '../../models/mensaje'
import { BurbujaMensaje } from './BurbujaMensaje'
import { useChatPage } from './ChatPage'
import { EJEMPLOS } from './ejemplos'
import { TarjetaClasificacion } from './TarjetaClasificacion'

export function ChatPage() {
  const chat = useChatPage()
  const { mensajes, clasificacion, cargando, enviando, esperaDecision, borrador } = chat
  const bloqueado = cargando || enviando || esperaDecision
  const vacio = mensajes.length === 0 && !cargando

  return (
    <section className="mx-auto flex w-full max-w-3xl flex-1 flex-col px-4 md:px-8">
      <div className="flex flex-wrap items-center justify-between gap-3 py-5">
        <h1 className="text-2xl font-bold">Agente</h1>
        {!vacio && (
          <Button variante="secundario" disabled={enviando} onClick={() => chat.empezarDeNuevo()}>
            Nueva conversación
          </Button>
        )}
      </div>

      <div className="flex-1 pb-6">
        {cargando && !chat.error && <Loader texto="Recuperando la conversación…" />}
        {vacio && (
          <div>
            <p className="text-tenue">
              Pega la reseña de un huésped o pregunta por las políticas del hotel. También puedes empezar con un
              ejemplo:
            </p>
            <ul className="mt-4 divide-y divide-linea border-y border-linea">
              {EJEMPLOS.map(({ titulo, texto }) => (
                <li key={titulo}>
                  <button
                    type="button"
                    onClick={() => chat.setBorrador(texto)}
                    className="w-full px-2 py-3 text-left transition-colors hover:bg-panel"
                  >
                    <span className="block text-sm font-semibold">{titulo}</span>
                    <span className="block text-sm text-tenue">{texto}</span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
        <ol role="log" aria-label="Conversación" className="grid gap-5">
          {mensajes.map((mensaje, i) => (
            <BurbujaMensaje key={i} mensaje={mensaje} />
          ))}
        </ol>
        {enviando && (
          <div className="mt-5">
            <Loader texto="El agente está trabajando. Puede tardar un minuto…" />
          </div>
        )}
      </div>

      <div className="sticky bottom-0 grid gap-3 border-t border-linea bg-fondo py-4">
        {clasificacion && <TarjetaClasificacion clasificacion={clasificacion} casoId={chat.casoId} />}
        {esperaDecision && (
          <p role="status" className="text-sm text-ambar">
            Esta conversación espera la decisión de un administrador. Para atender otra reseña, empieza una nueva.
          </p>
        )}
        {chat.error && (
          <p role="alert" className="text-sm text-coral">
            {chat.error}
          </p>
        )}
        <form onSubmit={chat.alEnviar} className="flex items-end gap-3">
          <Textarea
            etiqueta="Mensaje para el agente"
            ocultarEtiqueta
            placeholder="Escribe un mensaje"
            rows={1}
            maxLength={LARGO_MAXIMO}
            disabled={cargando || esperaDecision}
            readOnly={enviando}
            value={borrador}
            onChange={(evento) => chat.setBorrador(evento.target.value)}
            onKeyDown={chat.alPresionarTecla}
            className="max-h-48 min-h-11"
          />
          <Button type="submit" cargando={enviando} disabled={bloqueado || !borrador.trim()}>
            Enviar
          </Button>
        </form>
        <p className="text-xs text-tenue">
          {borrador.length >= LARGO_MAXIMO * 0.9
            ? `${borrador.length} de ${LARGO_MAXIMO} caracteres`
            : 'Si es un reclamo, agrega el código de reserva, por ejemplo R-102.'}
        </p>
      </div>
    </section>
  )
}
