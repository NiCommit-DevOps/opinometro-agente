import { Loader } from '@/shared/components/ui/Loader'
import { useChat } from '../../hooks/useChat'
import { BurbujaMensaje } from './BurbujaMensaje'
import { EJEMPLOS } from './ejemplos'

/** La conversación o, si aún no empieza, los ejemplos. */
export function ListaMensajes() {
  const { mensajes, cargando, enviando, error, setBorrador } = useChat()

  return (
    <>
      {cargando && !error && <Loader texto="Recuperando la conversación…" />}
      {mensajes.length === 0 && !cargando && (
        <div>
          <p className="text-tenue">
            Pega la reseña de un huésped o pregunta por las políticas del hotel. También puedes empezar con un ejemplo:
          </p>
          <ul className="mt-4 divide-y divide-linea border-y border-linea">
            {EJEMPLOS.map(({ titulo, texto }) => (
              <li key={titulo}>
                <button
                  type="button"
                  onClick={() => setBorrador(texto)}
                  className="w-full px-2 py-3 text-left transition-colors hover:bg-relieve/60"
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
    </>
  )
}
