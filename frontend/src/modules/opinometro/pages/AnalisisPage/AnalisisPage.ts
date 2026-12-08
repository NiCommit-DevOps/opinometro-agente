import { type SubmitEvent, useState } from 'react'
import { useNavigate } from 'react-router'
import useSWR from 'swr'
import { mensajeDeError } from '@/core/api/error-handler'
import { useChat } from '@/modules/agente/hooks/useChat'
import type { EstadoServicio, Prediccion } from '../../models/prediccion'
import { obtenerEstado, predecir } from '../../services/opinometro'

const SERVICIO = 'el servicio de predicción'

export function useAnalisisPage() {
  const navegar = useNavigate()
  const chat = useChat()
  const { data: estado, error: errorEstado } = useSWR<EstadoServicio, unknown>('/status', obtenerEstado)
  const [resena, setResena] = useState('')
  const [prediccion, setPrediccion] = useState<Prediccion | null>(null)
  const [analizando, setAnalizando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  /** El resultado solo vale para el texto analizado: si cambia, se descarta. */
  function cambiarResena(texto: string) {
    setResena(texto)
    setPrediccion(null)
    setError(null)
  }

  async function analizar(evento: SubmitEvent) {
    evento.preventDefault()
    if (analizando) return
    setPrediccion(null)
    setError(null)
    setAnalizando(true)
    try {
      setPrediccion(await predecir(resena.trim()))
    } catch (fallo) {
      setError(mensajeDeError(fallo, SERVICIO))
    } finally {
      setAnalizando(false)
    }
  }

  function enviarAlAgente() {
    chat.empezarDeNuevo(resena.trim())
    void navegar('/agente')
  }

  return {
    resena,
    cambiarResena,
    prediccion,
    analizando,
    analizar,
    enviarAlAgente,
    agenteOcupado: chat.enviando,
    esValida: /\p{L}/u.test(resena),
    simulado: (prediccion ?? estado)?.modo === 'simulado',
    error: error ?? (errorEstado && !prediccion ? mensajeDeError(errorEstado, SERVICIO) : null),
  }
}
