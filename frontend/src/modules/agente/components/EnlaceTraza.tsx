import { Link } from 'react-router'
import { embebido } from '@/shared/utils/embebido'

/** Abre el recorrido del agente. */
export function EnlaceTraza({ id }: { id: number }) {
  return (
    <Link
      to={`/ejecuciones/${id}`}
      target={embebido ? '_top' : undefined}
      className="px-1 py-1.5 text-sm text-menta underline-offset-4 hover:underline"
    >
      Ver traza
    </Link>
  )
}
