import { Badge } from '@/shared/components/ui/Badge'
import type { MensajeChat } from '../../hooks/useChat'
import { NOMBRE_RUTA } from '../../models/mensaje'
import { EnlaceTraza } from '../../components/EnlaceTraza'
import { EstadoBadge } from '../../components/EstadoBadge'

/** El contenido se muestra como texto, nunca como HTML: proviene de un modelo. */
export function BurbujaMensaje({ mensaje }: { mensaje: MensajeChat }) {
  const { role, content, atencion, decidida } = mensaje
  const esUsuario = role === 'user'

  return (
    <li className={`flex flex-col gap-1.5 ${esUsuario ? 'items-end' : 'items-start'}`}>
      <span className="sr-only">{esUsuario ? 'Tú:' : 'Agente:'}</span>
      <p
        className={`max-w-[90%] rounded-xl px-4 py-3 leading-relaxed break-words whitespace-pre-wrap md:max-w-[80%] ${
          esUsuario ? 'bg-relieve' : 'border border-linea bg-panel'
        }`}
      >
        {content}
      </p>
      {atencion && (
        <div className="flex flex-wrap items-center gap-1.5">
          {decidida ? <Badge>Ya se decidió</Badge> : <EstadoBadge estado={atencion.estado} />}
          {atencion.ruta && <Badge>Ruta: {NOMBRE_RUTA[atencion.ruta]}</Badge>}
          <EnlaceTraza id={atencion.ejecucion_id} />
        </div>
      )}
    </li>
  )
}
