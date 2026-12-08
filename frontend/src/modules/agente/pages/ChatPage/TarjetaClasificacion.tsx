import { SentimientoBadge } from '@/shared/components/ui/SentimientoBadge'
import { Badge } from '@/shared/components/ui/Badge'
import type { Clasificacion } from '@/shared/utils/clasificacion'
import { formatearPorcentaje } from '@/shared/utils/formato'

/** La última reseña que clasificó el agente en esta conversación. */
export function TarjetaClasificacion({
  clasificacion,
  casoId,
}: {
  clasificacion: Clasificacion
  casoId: number | null
}) {
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <span className="text-tenue">Reseña actual:</span>
      <SentimientoBadge clasificacion={clasificacion} />
      <span className="font-semibold tabular-nums">{formatearPorcentaje(clasificacion.probabilidad)}</span>
      <Badge>{casoId ? `Caso ${casoId}` : 'Sin caso'}</Badge>
    </div>
  )
}
