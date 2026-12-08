import { EncabezadoPagina } from '@/shared/components/layout/EncabezadoPagina'
import { AvisoError } from '@/shared/components/ui/AvisoError'
import { Badge } from '@/shared/components/ui/Badge'
import { Loader } from '@/shared/components/ui/Loader'
import { formatearFecha, formatearPorcentaje } from '@/shared/utils/formato'
import { CasoModal } from './CasoModal'
import { useCasosPage } from './CasosPage'

export function CasosPage() {
  const { casos, error, recargar, abierto, abrir, cerrar } = useCasosPage()

  return (
    <section className="mx-auto grid w-full max-w-[1440px] gap-8 px-[6%] py-12 md:py-16">
      <EncabezadoPagina antetitulo="Casos" titulo="Lo que hay" enfasis="por resolver.">
        Reclamos que registró el agente.
      </EncabezadoPagina>

      {error && <AvisoError mensaje={error} alReintentar={recargar} />}
      {!casos && !error && <Loader texto="Cargando casos…" />}
      {casos?.length === 0 && <p className="text-tenue">Todavía no hay casos registrados.</p>}

      {casos && casos.length > 0 && (
        <ul className="divide-y divide-linea border-y border-linea">
          {casos.map((caso) => (
            <li key={caso.id}>
              <button
                type="button"
                onClick={() => abrir(caso.id)}
                className="grid w-full gap-1 px-2 py-5 text-left transition-colors hover:bg-panel"
              >
                <span className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold">Caso {caso.id}</span>
                  <Badge>{caso.codigo_reserva}</Badge>
                  <Badge tono="negativo">Negativo, {formatearPorcentaje(caso.probabilidad)}</Badge>
                  {caso.descuento !== null && <Badge tono="positivo">Descuento del {caso.descuento} %</Badge>}
                  <span className="ml-auto text-sm text-tenue tabular-nums">{formatearFecha(caso.creado_en)}</span>
                </span>
                <span className="text-sm break-words text-tenue">{caso.resumen}</span>
              </button>
            </li>
          ))}
        </ul>
      )}

      {abierto !== null && <CasoModal id={abierto} alCerrar={cerrar} />}
    </section>
  )
}
