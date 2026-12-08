import { type KeyboardEvent, type SubmitEvent, useEffect } from 'react'
import { useChat } from '../../hooks/useChat'

export function useChatPage() {
  const chat = useChat()
  const { enviar } = chat

  // Muestra siempre lo último de la conversación.
  useEffect(() => {
    if (chat.mensajes.length > 0) window.scrollTo({ top: document.documentElement.scrollHeight })
  }, [chat.mensajes.length])

  function alEnviar(evento: SubmitEvent) {
    evento.preventDefault()
    void enviar()
  }

  /** Enter envía; Mayús + Enter agrega una línea. */
  function alPresionarTecla(evento: KeyboardEvent) {
    if (evento.key !== 'Enter' || evento.shiftKey || evento.nativeEvent.isComposing) return
    evento.preventDefault()
    void enviar()
  }

  return { ...chat, alEnviar, alPresionarTecla }
}
