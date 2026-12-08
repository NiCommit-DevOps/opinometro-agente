import { EncabezadoPagina } from '@/shared/components/layout/EncabezadoPagina'
import { AvisoError } from '@/shared/components/ui/AvisoError'
import { Button } from '@/shared/components/ui/Button'
import { Card } from '@/shared/components/ui/Card'
import { Loader } from '@/shared/components/ui/Loader'
import { formatearCosto, formatearFecha, formatearNumero } from '@/shared/utils/formato'
import { EstadoBadge } from '../../components/EstadoBadge'
import type { Traza } from '../../models/ejecucion'
import { LineaDeTiempo } from './LineaDeTiempo'
import { useTrazaPage } from './TrazaPage'

export function TrazaPage() {
  const { id, traza, error, recargar, volver, descargar } = useTrazaPage()

  return (
    <section className="mx-auto grid w-full max-w-[1440px] gap-8 px-[6%] py-12 md:py-16">
      <EncabezadoPagina antetitulo={`Traza ${id}`} titulo="El recorrido" enfasis="del agente.">
        <div className="flex gap-3">
          <Button variante="secundario" onClick={volver}>
            Volver
          </Button>
          <Button variante="secundario" disabled={!traza} onClick={descargar}>
            Descargar JSON
          </Button>
        </div>
      </EncabezadoPagina>

      {error && <AvisoError mensaje={error} alReintentar={recargar} />}
      {!traza && !error && <Loader texto="Cargando la traza…" />}
      {traza && <Contenido traza={traza} />}
    </section>
  )
}

function Contenido({ traza }: { traza: Traza }) {
  return (
    <>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-tenue tabular-nums">
        <EstadoBadge estado={traza.estado} />
        <span>{formatearFecha(traza.creada_en)}</span>
        <span>
          {formatearNumero(traza.tokens_entrada)} tokens de entrada y {formatearNumero(traza.tokens_salida)} de salida
        </span>
        <span title="En el plan gratuito de Gemini no se cobra">{formatearCosto(traza.costo_usd)} en el plan de pago</span>
      </div>
      <Mensaje titulo="Mensaje recibido" texto={traza.mensaje} />
      {traza.pasos.length > 0 ? (
        <LineaDeTiempo pasos={traza.pasos} />
      ) : (
        <p className="text-tenue">Todavía no hay pasos registrados.</p>
      )}
      {traza.respuesta && <Mensaje titulo="Respuesta del agente" texto={traza.respuesta} />}
    </>
  )
}

function Mensaje({ titulo, texto }: { titulo: string; texto: string }) {
  return (
    <Card>
      <h2 className="text-sm font-semibold text-tenue">{titulo}</h2>
      <p className="mt-1 break-words whitespace-pre-wrap">{texto}</p>
    </Card>
  )
}
