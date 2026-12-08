import { useLocation, useNavigate, useParams } from 'react-router'
import { mensajeDeError } from '@/core/api/error-handler'
import { useTraza } from '../../hooks/useTraza'

export function useTrazaPage() {
  const { id = '' } = useParams()
  const navegar = useNavigate()
  const { key } = useLocation()
  const { data: traza, error, mutate } = useTraza(encodeURIComponent(id))

  function volver() {
    // «default» indica que se abrió directamente: no hay pantalla anterior.
    void (key === 'default' ? navegar('/agente') : navegar(-1))
  }

  /** Guarda la traza como evidencia. */
  function descargar() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(traza, null, 2)], { type: 'application/json' }))
    const enlace = document.createElement('a')
    enlace.href = url
    enlace.download = `traza-${id}.json`
    enlace.click()
    URL.revokeObjectURL(url)
  }

  return {
    id,
    traza,
    error: error ? mensajeDeError(error, 'el agente') : null,
    recargar: () => void mutate(),
    volver,
    descargar,
  }
}
