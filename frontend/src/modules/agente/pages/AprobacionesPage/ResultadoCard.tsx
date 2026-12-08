import { Card } from '@/shared/components/ui/Card'
import { EnlaceTraza } from '../../components/EnlaceTraza'
import type { ResultadoDecision } from '../../models/aprobacion'

/** Cómo terminó la atención después de la decisión. */
export function ResultadoCard({ resultado, casoId }: { resultado: ResultadoDecision; casoId: number }) {
  const { porcentaje_aplicado: porcentaje, ejecucion_id, estado, respuesta } = resultado
  return (
    <Card role="status" className="border-menta/50">
      <p className="font-semibold text-menta">
        {porcentaje === null
          ? `Rechazaste el descuento del caso ${casoId}.`
          : `Se aplicó un descuento del ${porcentaje} % al caso ${casoId}.`}
      </p>
      <p className="mt-3 text-sm font-semibold text-tenue">
        {estado === 'ERROR_AGENTE' ? 'Tu decisión se guardó, pero el agente no pudo responder' : 'Respuesta del agente'}
      </p>
      <p className="mt-0.5 break-words whitespace-pre-wrap">{respuesta}</p>
      <p className="mt-2">
        <EnlaceTraza id={ejecucion_id} />
      </p>
    </Card>
  )
}
