import { Button } from '@/shared/components/ui/Button'
import { Card } from '@/shared/components/ui/Card'
import { SentimientoBadge } from '@/shared/components/ui/SentimientoBadge'
import { formatearPorcentaje } from '@/shared/utils/formato'
import { EnlaceTraza } from '../../components/EnlaceTraza'
import type { Aprobacion, TipoDecision } from '../../models/aprobacion'

interface Props {
  aprobacion: Aprobacion
  alDecidir: (tipo: TipoDecision) => void
}

/** Qué quiere hacer el agente y por qué lo propone. */
export function PropuestaCard({ aprobacion, alDecidir }: Props) {
  const { accion, caso_id, contexto, ejecucion_id } = aprobacion

  return (
    <Card className="grid gap-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-bold">
          Descuento del {accion.entrada.porcentaje} % para el caso {caso_id}
        </h2>
        <div className="flex items-center gap-2 text-sm">
          <SentimientoBadge clasificacion={contexto} />
          <span className="font-semibold tabular-nums">{formatearPorcentaje(contexto.probabilidad)}</span>
        </div>
      </div>

      <dl className="grid gap-3">
        <div>
          <dt className="text-sm font-semibold text-tenue">Reseña del huésped</dt>
          <dd className="mt-0.5 break-words whitespace-pre-wrap">{contexto.resena}</dd>
        </div>
        <div>
          <dt className="text-sm font-semibold text-tenue">Por qué lo propone el agente</dt>
          <dd className="mt-0.5 break-words whitespace-pre-wrap">{contexto.razon}</dd>
        </div>
      </dl>

      <div className="flex flex-wrap items-center gap-3">
        <Button onClick={() => alDecidir('aprobar')}>Aprobar</Button>
        <Button variante="secundario" onClick={() => alDecidir('corregir')}>
          Corregir
        </Button>
        <Button variante="peligro" onClick={() => alDecidir('rechazar')}>
          Rechazar
        </Button>
        <EnlaceTraza id={ejecucion_id} />
      </div>
    </Card>
  )
}
