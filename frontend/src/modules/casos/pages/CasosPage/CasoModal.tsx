import type { ReactNode } from 'react'
import { mensajeDeError } from '@/core/api/error-handler'
import { AvisoError } from '@/shared/components/ui/AvisoError'
import { Button } from '@/shared/components/ui/Button'
import { Loader } from '@/shared/components/ui/Loader'
import { Modal } from '@/shared/components/ui/Modal'
import { SentimientoBadge } from '@/shared/components/ui/SentimientoBadge'
import { formatearFecha, formatearPorcentaje } from '@/shared/utils/formato'
import { useCaso } from '../../hooks/useCasos'
import type { CasoDetalle } from '../../models/caso'

export function CasoModal({ id, alCerrar }: { id: number; alCerrar: () => void }) {
  const { data: caso, error, mutate } = useCaso(id)

  return (
    <Modal titulo={`Caso ${id}`} alCerrar={alCerrar}>
      {error ? (
        <AvisoError mensaje={mensajeDeError(error, 'el backend')} alReintentar={() => void mutate()} />
      ) : caso ? (
        <Detalle caso={caso} />
      ) : (
        <Loader texto="Cargando el caso…" />
      )}
      <div className="mt-5 flex justify-end">
        <Button variante="secundario" onClick={alCerrar}>
          Cerrar
        </Button>
      </div>
    </Modal>
  )
}

function Detalle({ caso }: { caso: CasoDetalle }) {
  const { compensacion } = caso
  return (
    <dl className="grid gap-3">
      <Dato nombre="Reserva">{caso.codigo_reserva}</Dato>
      <Dato nombre="Reseña">{caso.resena}</Dato>
      <Dato nombre="Sentimiento">
        <SentimientoBadge clasificacion={caso} /> {formatearPorcentaje(caso.probabilidad)}
      </Dato>
      <Dato nombre="Resumen">{caso.resumen}</Dato>
      <Dato nombre="Registrado por">
        {caso.registrado_por}, {formatearFecha(caso.creado_en)}
      </Dato>
      <Dato nombre="Descuento">
        {compensacion
          ? `${compensacion.porcentaje} %, aprobado por ${compensacion.aprobado_por} (${formatearFecha(compensacion.creado_en)})`
          : 'Ninguno'}
      </Dato>
      {compensacion && <Dato nombre="Motivo del descuento">{compensacion.motivo}</Dato>}
    </dl>
  )
}

function Dato({ nombre, children }: { nombre: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm font-semibold text-tenue">{nombre}</dt>
      <dd className="mt-0.5 break-words whitespace-pre-wrap">{children}</dd>
    </div>
  )
}
