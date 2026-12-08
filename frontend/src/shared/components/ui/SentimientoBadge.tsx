import { type Clasificacion, esConcluyente } from '@/shared/utils/clasificacion'
import { Badge } from './Badge'

export function SentimientoBadge({ clasificacion }: { clasificacion: Clasificacion }) {
  const positivo = clasificacion.sentimiento === 'Positivo'
  const tono = !esConcluyente(clasificacion) ? 'aviso' : positivo ? 'positivo' : 'negativo'
  return <Badge tono={tono}>{clasificacion.sentimiento}</Badge>
}
