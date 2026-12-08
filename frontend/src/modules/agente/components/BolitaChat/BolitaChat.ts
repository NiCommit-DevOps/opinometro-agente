import { type KeyboardEvent, type MouseEvent, useEffect, useRef, useState } from 'react'
import { useChat } from '../../hooks/useChat'

const esCelular = () => window.matchMedia('(width < 48rem)').matches

export function useBolitaChat() {
  const { mensajes, enviando, empezarDeNuevo } = useChat()
  const [abierto, setAbierto] = useState(false)
  const bolita = useRef<HTMLButtonElement>(null)
  const panel = useRef<HTMLElement>(null)
  const lista = useRef<HTMLDivElement>(null)

  // Al abrir, deja listo para escribir.
  useEffect(() => {
    if (abierto) (panel.current?.querySelector('textarea:enabled') as HTMLElement | null ?? panel.current)?.focus()
  }, [abierto])

  // Muestra siempre lo último de la conversación.
  useEffect(() => {
    if (abierto && mensajes.length > 0) lista.current?.scrollTo({ top: lista.current.scrollHeight })
  }, [abierto, enviando, mensajes.length])

  function cerrar() {
    setAbierto(false)
    bolita.current?.focus()
  }

  function alPresionarTecla(evento: KeyboardEvent) {
    if (evento.key === 'Escape' && !evento.nativeEvent.isComposing) cerrar()
  }

  /** En el celular el panel tapa la pantalla: se cierra para mostrar la página que abrió un enlace. */
  function alHacerClic(evento: MouseEvent) {
    if (esCelular() && (evento.target as Element).closest('a')) setAbierto(false)
  }

  return {
    abierto,
    bolita,
    panel,
    lista,
    vacio: mensajes.length === 0,
    enviando,
    alternar: () => (abierto ? cerrar() : setAbierto(true)),
    cerrar,
    empezarDeNuevo,
    alPresionarTecla,
    alHacerClic,
  }
}
