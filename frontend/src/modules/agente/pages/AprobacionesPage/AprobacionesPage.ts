import { useState } from 'react'
import { mensajeDeError } from '@/core/api/error-handler'
import { useAprobaciones } from '../../hooks/useAprobaciones'
import type { Aprobacion, Decision, ResultadoDecision, TipoDecision } from '../../models/aprobacion'
import { decidir } from '../../services/aprobacion'

export interface DecisionEnCurso {
  aprobacion: Aprobacion
  tipo: TipoDecision
}

export function useAprobacionesPage() {
  const { data: aprobaciones, error, mutate } = useAprobaciones()
  const [enCurso, setEnCurso] = useState<DecisionEnCurso | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [errorDecision, setErrorDecision] = useState<string | null>(null)
  const [resultado, setResultado] = useState<(ResultadoDecision & { casoId: number }) | null>(null)

  function abrir(aprobacion: Aprobacion, tipo: TipoDecision) {
    setErrorDecision(null)
    setResultado(null)
    setEnCurso({ aprobacion, tipo })
  }

  function cerrar() {
    if (!enviando) setEnCurso(null)
  }

  async function confirmar(decision: Decision) {
    if (!enCurso || enviando) return
    const { id, caso_id } = enCurso.aprobacion
    setEnviando(true)
    setErrorDecision(null)
    try {
      const respuesta = await decidir(id, decision)
      setResultado({ ...respuesta, casoId: caso_id })
      setEnCurso(null)
    } catch (fallo) {
      setErrorDecision(mensajeDeError(fallo, 'el agente'))
    } finally {
      setEnviando(false)
      void mutate()
    }
  }

  return {
    aprobaciones,
    errorCarga: error ? mensajeDeError(error, 'el agente') : null,
    recargar: () => void mutate(),
    enCurso,
    enviando,
    errorDecision,
    resultado,
    abrir,
    cerrar,
    confirmar,
  }
}
