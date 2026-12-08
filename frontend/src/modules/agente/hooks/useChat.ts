import { createContext, useContext } from 'react'
import type { Clasificacion } from '@/shared/utils/clasificacion'
import type { Atencion, Mensaje } from '../models/mensaje'

export interface MensajeChat extends Mensaje {
  /** Solo en las respuestas recibidas en esta pestaña. */
  atencion?: Atencion
  /** Esperaba a un administrador, que ya decidió. */
  decidida?: boolean
}

export interface Chat {
  mensajes: MensajeChat[]
  clasificacion: Clasificacion | null
  casoId: number | null
  borrador: string
  setBorrador: (texto: string) => void
  /** Recupera la conversación después de recargar la página. */
  cargando: boolean
  /** El agente está respondiendo. */
  enviando: boolean
  /** Un administrador debe decidir antes de continuar. */
  esperaDecision: boolean
  error: string | null
  enviar: () => Promise<void>
  empezarDeNuevo: (borrador?: string) => void
}

export const ChatContext = createContext<Chat | null>(null)

export function useChat(): Chat {
  const chat = useContext(ChatContext)
  if (!chat) throw new Error('useChat debe usarse dentro de ChatProvider.')
  return chat
}
