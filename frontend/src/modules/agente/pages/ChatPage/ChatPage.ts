import { useEffect } from 'react'
import { useChat } from '../../hooks/useChat'

export function useChatPage() {
  const { mensajes, cargando, enviando, empezarDeNuevo } = useChat()

  // Muestra siempre lo último de la conversación.
  useEffect(() => {
    if (mensajes.length > 0) window.scrollTo({ top: document.documentElement.scrollHeight })
  }, [mensajes.length])

  return { vacio: mensajes.length === 0 && !cargando, enviando, empezarDeNuevo }
}
