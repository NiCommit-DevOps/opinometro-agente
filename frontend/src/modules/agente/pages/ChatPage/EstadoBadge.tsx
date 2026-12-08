import { Badge, type Tono } from '@/shared/components/ui/Badge'
import type { Estado } from '../../models/mensaje'

const ESTADOS: Record<Estado, { texto: string; tono: Tono }> = {
  EN_PROCESO: { texto: 'En proceso', tono: 'neutro' },
  RESPONDIDO: { texto: 'Respondido', tono: 'positivo' },
  FALTA_INFORMACION: { texto: 'Falta información', tono: 'aviso' },
  FUERA_DE_ALCANCE: { texto: 'Fuera de alcance', tono: 'neutro' },
  REVISION_HUMANA: { texto: 'Revisión humana', tono: 'aviso' },
  PENDIENTE_APROBACION: { texto: 'Pendiente de aprobación', tono: 'aviso' },
  ERROR_PREDICCION: { texto: 'Predicción no disponible', tono: 'negativo' },
  ERROR_AGENTE: { texto: 'Error del agente', tono: 'negativo' },
}

export function EstadoBadge({ estado }: { estado: Estado }) {
  const { texto, tono } = ESTADOS[estado]
  return <Badge tono={tono}>{texto}</Badge>
}
