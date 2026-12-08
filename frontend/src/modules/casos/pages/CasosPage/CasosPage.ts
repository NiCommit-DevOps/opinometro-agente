import { useState } from 'react'
import { mensajeDeError } from '@/core/api/error-handler'
import { useCasos } from '../../hooks/useCasos'

export function useCasosPage() {
  const { data: casos, error, mutate } = useCasos()
  const [abierto, setAbierto] = useState<number | null>(null)

  return {
    casos,
    error: error ? mensajeDeError(error, 'el backend') : null,
    recargar: () => void mutate(),
    abierto,
    abrir: setAbierto,
    cerrar: () => setAbierto(null),
  }
}
