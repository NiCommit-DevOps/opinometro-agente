import { AvisoError } from '@/shared/components/ui/AvisoError'
import { Loader } from '@/shared/components/ui/Loader'
import { useAprobacionesPage } from './AprobacionesPage'
import { DecisionModal } from './DecisionModal'
import { PropuestaCard } from './PropuestaCard'
import { ResultadoCard } from './ResultadoCard'

export function AprobacionesPage() {
  const pagina = useAprobacionesPage()
  const { aprobaciones, enCurso, errorCarga, resultado } = pagina

  return (
    <section className="mx-auto grid w-full max-w-3xl gap-5 px-4 py-5 md:px-8">
      <div>
        <h1 className="text-2xl font-bold">Aprobaciones</h1>
        <p className="mt-1 text-tenue">Descuentos que propuso el agente y esperan tu decisión.</p>
      </div>

      {resultado && <ResultadoCard resultado={resultado} casoId={resultado.casoId} />}
      {errorCarga && <AvisoError mensaje={errorCarga} alReintentar={pagina.recargar} />}
      {!aprobaciones && !errorCarga && <Loader texto="Cargando propuestas…" />}
      {aprobaciones?.length === 0 && <p className="text-tenue">No hay propuestas pendientes.</p>}

      <ul className="grid gap-4">
        {aprobaciones?.map((aprobacion) => (
          <li key={aprobacion.id}>
            <PropuestaCard aprobacion={aprobacion} alDecidir={(tipo) => pagina.abrir(aprobacion, tipo)} />
          </li>
        ))}
      </ul>

      {enCurso && (
        <DecisionModal
          aprobacion={enCurso.aprobacion}
          tipo={enCurso.tipo}
          enviando={pagina.enviando}
          error={pagina.errorDecision}
          alConfirmar={pagina.confirmar}
          alCerrar={pagina.cerrar}
        />
      )}
    </section>
  )
}
