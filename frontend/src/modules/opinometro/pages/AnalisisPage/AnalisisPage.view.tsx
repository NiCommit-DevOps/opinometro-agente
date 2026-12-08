import { Button } from '@/shared/components/ui/Button'
import { Card } from '@/shared/components/ui/Card'
import { Textarea } from '@/shared/components/ui/Textarea'
import { LARGO_MAXIMO } from '../../models/prediccion'
import { useAnalisisPage } from './AnalisisPage'
import { ResultadoPrediccion } from './ResultadoPrediccion'

export function AnalisisPage() {
  const pagina = useAnalisisPage()
  const { resena, prediccion, analizando } = pagina

  return (
    <section className="mx-auto grid w-full max-w-3xl gap-5 px-4 py-5 md:px-8">
      <div>
        <h1 className="text-2xl font-bold">Análisis</h1>
        <p className="mt-1 text-tenue">Descubre si una reseña es positiva o negativa.</p>
      </div>

      {pagina.simulado && (
        <p role="alert" className="rounded-lg bg-ambar/10 px-4 py-3 text-sm text-ambar">
          Opinómetro está en modo simulado: los resultados no son reales.
        </p>
      )}

      <form onSubmit={pagina.analizar} className="grid gap-3">
        <Textarea
          etiqueta="Reseña del huésped"
          placeholder="La habitación estaba limpia y el personal fue muy amable…"
          rows={5}
          maxLength={LARGO_MAXIMO}
          readOnly={analizando}
          value={resena}
          onChange={(evento) => pagina.cambiarResena(evento.target.value)}
          className="min-h-36"
        />
        <div className="flex items-center justify-between gap-3">
          <span className="text-sm text-tenue tabular-nums">
            {resena.length} de {LARGO_MAXIMO}
          </span>
          <Button type="submit" cargando={analizando} disabled={!pagina.esValida}>
            Analizar
          </Button>
        </div>
      </form>

      {pagina.error && (
        <p role="alert" className="text-sm text-coral">
          {pagina.error}
        </p>
      )}

      <div aria-live="polite">
        {prediccion && (
          <Card className="flex flex-wrap items-center justify-between gap-4">
            <ResultadoPrediccion prediccion={prediccion} />
            <Button disabled={pagina.agenteOcupado} onClick={pagina.enviarAlAgente}>
              {pagina.agenteOcupado ? 'El agente está ocupado' : 'Enviar al agente'}
            </Button>
          </Card>
        )}
      </div>
    </section>
  )
}
