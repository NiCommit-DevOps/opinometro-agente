import { useEffect, useEffectEvent } from 'react'
import { avisarAPagina } from '@/shared/utils/embebido'
import { useChat } from '../../hooks/useChat'

/** Recibe la reseña que se analizó en la página principal y la deja escrita, sin enviarla. */
export function useResenaRecibida() {
  const { enviando, empezarDeNuevo } = useChat()
  const recibir = useEffectEvent((texto: string) => {
    empezarDeNuevo(texto)
    avisarAPagina('recibida')
  })

  useEffect(() => {
    if (enviando) return // al terminar, vuelve a avisar que está listo
    function alRecibir({ origin, source, data }: MessageEvent<{ tipo?: string; texto?: string } | null>) {
      if (origin !== window.location.origin || source !== window.parent) return
      if (data?.tipo === 'opinometro:resena' && data.texto) recibir(data.texto)
    }
    window.addEventListener('message', alRecibir)
    avisarAPagina('listo')
    return () => window.removeEventListener('message', alRecibir)
  }, [enviando])
}
