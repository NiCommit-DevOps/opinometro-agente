import { SentimientoBadge } from '@/shared/components/ui/SentimientoBadge'
import { esConcluyente } from '@/shared/utils/clasificacion'
import { formatearPorcentaje } from '@/shared/utils/formato'
import type { Prediccion } from '../../models/prediccion'

export function ResultadoPrediccion({ prediccion }: { prediccion: Prediccion }) {
  const concluyente = esConcluyente(prediccion)
  return (
    <div>
      <div className="flex items-center gap-3">
        <span className="text-3xl font-extrabold tabular-nums">{formatearPorcentaje(prediccion.probabilidad)}</span>
        <SentimientoBadge clasificacion={prediccion} />
      </div>
      <p className={`mt-2 text-sm ${concluyente ? 'text-tenue' : 'text-ambar'}`}>
        {concluyente
          ? 'Es la probabilidad que calculó el modelo del primer parcial.'
          : 'No es concluyente: con menos de 70 %, debe revisarla una persona.'}
      </p>
    </div>
  )
}
