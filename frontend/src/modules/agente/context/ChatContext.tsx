import axios from 'axios'
import { type ReactNode, useEffect, useState } from 'react'
import useSWR, { useSWRConfig } from 'swr'
import { mensajeDeError } from '@/core/api/error-handler'
import { INTERVALO_MS } from '../hooks/useAprobaciones'
import { type Chat, ChatContext } from '../hooks/useChat'
import type { Atencion, Conversacion, Mensaje } from '../models/mensaje'
import { enviarMensaje, obtenerConversacion, rutaConversacion } from '../services/agente'

const CLAVE = 'opinometro.chat'

/** Lo que se conserva al recargar la página. Los mensajes se vuelven a pedir al agente. */
interface Guardado {
  conversacionId: number | null
  /** Cómo se atendió cada respuesta, según su posición en el historial. */
  atenciones: Record<number, Atencion>
}

const VACIO: Guardado = { conversacionId: null, atenciones: {} }

function leerGuardado(): Guardado {
  const texto = sessionStorage.getItem(CLAVE)
  return texto ? (JSON.parse(texto) as Guardado) : VACIO
}

/** Está por encima de las pantallas para que la conversación siga al cambiar de una a otra. */
export function ChatProvider({ children }: { children: ReactNode }) {
  const { mutate } = useSWRConfig()
  const [guardado, setGuardado] = useState(leerGuardado)
  const [borrador, setBorrador] = useState('')
  const [enEspera, setEnEspera] = useState<string | null>(null)
  const [errorEnvio, setErrorEnvio] = useState<string | null>(null)
  const { conversacionId, atenciones } = guardado
  const estaPendiente = (posicion: number) => atenciones[posicion]?.estado === 'PENDIENTE_APROBACION'

  useEffect(() => sessionStorage.setItem(CLAVE, JSON.stringify(guardado)), [guardado])

  const { data: conversacion, error: errorCarga } = useSWR<Conversacion, unknown>(
    conversacionId === null ? null : rutaConversacion(conversacionId),
    obtenerConversacion,
    {
      // Mientras un administrador decide, consulta si ya llegó la respuesta final.
      refreshInterval: (actual) => (actual && estaPendiente(actual.historial.length - 1) ? INTERVALO_MS : 0),
      onError: (fallo) => {
        if (axios.isAxiosError(fallo) && fallo.response?.status === 404) empezarDeNuevo()
      },
    },
  )

  const historial = conversacion?.historial ?? []
  const cargando = conversacionId !== null && !conversacion
  const enviando = enEspera !== null
  const esperaDecision = estaPendiente(historial.length - 1)

  function empezarDeNuevo(texto = '') {
    setGuardado(VACIO)
    setBorrador(texto)
    setErrorEnvio(null)
  }

  async function enviar() {
    const mensaje = borrador.trim()
    if (!mensaje || enviando || cargando || esperaDecision) return
    setEnEspera(mensaje)
    setBorrador('')
    setErrorEnvio(null)
    try {
      const r = await enviarMensaje(conversacionId, mensaje)
      const turno: Mensaje[] = [
        { role: 'user', content: mensaje },
        { role: 'assistant', content: r.respuesta },
      ]
      const actualizada: Conversacion = {
        id: r.conversacion_id,
        historial: [...historial, ...turno],
        clasificacion: r.clasificacion,
        caso_id: r.caso_id,
      }
      void mutate(rutaConversacion(r.conversacion_id), actualizada, { revalidate: false })
      if (r.caso_id !== null) void mutate('/casos') // la bolita puede estar abierta sobre esa lista
      setGuardado({
        conversacionId: r.conversacion_id,
        atenciones: {
          ...atenciones,
          [historial.length + 1]: { ejecucion_id: r.ejecucion_id, estado: r.estado, ruta: r.ruta },
        },
      })
    } catch (fallo) {
      setErrorEnvio(mensajeDeError(fallo, 'el agente'))
      setBorrador(mensaje) // para no tener que escribirlo otra vez
      if (conversacionId) void mutate(rutaConversacion(conversacionId))
    } finally {
      setEnEspera(null)
    }
  }

  const chat: Chat = {
    mensajes: [
      ...historial.map((mensaje, i) => ({
        ...mensaje,
        atencion: atenciones[i],
        decidida: estaPendiente(i) && i < historial.length - 1,
      })),
      ...(enEspera !== null ? [{ role: 'user' as const, content: enEspera }] : []),
    ],
    clasificacion: conversacion?.clasificacion ?? null,
    casoId: conversacion?.caso_id ?? null,
    borrador,
    setBorrador,
    cargando,
    enviando,
    esperaDecision,
    error: errorEnvio ?? (errorCarga ? mensajeDeError(errorCarga, 'el agente') : null),
    enviar,
    empezarDeNuevo,
  }

  return <ChatContext value={chat}>{children}</ChatContext>
}
