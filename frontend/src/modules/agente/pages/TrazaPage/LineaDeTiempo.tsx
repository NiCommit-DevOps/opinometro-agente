import { Badge, type Tono } from '@/shared/components/ui/Badge'
import { formatearNumero } from '@/shared/utils/formato'
import type { Paso, TipoPaso } from '../../models/ejecucion'
import { describir, esFallo, PATRON } from './describir'

const TONOS: Record<TipoPaso, Tono> = {
  RUTA: 'neutro',
  HERRAMIENTA: 'positivo',
  PAUSA: 'aviso',
  DECISION_HUMANA: 'aviso',
  ERROR: 'negativo',
}

const NIVELES: Record<string, string> = {
  AUTOMATICO: 'automático',
  NOTIFICAR: 'notificar',
  APROBAR: 'aprobar',
}

/** Los pasos del agente, en orden. */
export function LineaDeTiempo({ pasos }: { pasos: Paso[] }) {
  return (
    <ol aria-label="Pasos del agente">
      {pasos.map((paso) => (
        <PasoItem key={paso.orden} paso={paso} />
      ))}
    </ol>
  )
}

function PasoItem({ paso }: { paso: Paso }) {
  const { titulo, detalle } = describir(paso)
  const fallo = esFallo(paso)
  const patron = PATRON[paso.tipo]

  return (
    <li className="group flex gap-4">
      <div aria-hidden="true" className="flex flex-col items-center">
        <span
          className={`grid size-8 shrink-0 place-items-center rounded-full border text-sm font-bold tabular-nums ${
            fallo ? 'border-coral text-coral' : 'border-linea bg-relieve'
          }`}
        >
          {paso.orden}
        </span>
        <span className="w-px flex-1 bg-linea group-last:hidden" />
      </div>
      <div className="min-w-0 flex-1 pb-6">
        <p className={`pt-1 font-semibold break-words ${fallo ? 'text-coral' : ''}`}>{titulo}</p>
        {detalle && <p className="mt-0.5 text-sm break-words text-tenue">{detalle}</p>}
        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-tenue">
          {patron ? <Badge tono={TONOS[paso.tipo]}>{patron}</Badge> : <Badge tono="negativo">Error</Badge>}
          {paso.tipo !== 'RUTA' && paso.tipo !== 'DECISION_HUMANA' && (
            <code className="break-all">{paso.nombre}</code>
          )}
          {paso.nivel && <span>Nivel: {NIVELES[paso.nivel] ?? paso.nivel}</span>}
          {paso.duracion_ms !== null && <span className="tabular-nums">{formatearNumero(paso.duracion_ms)} ms</span>}
        </div>
        <details className="mt-1">
          <summary className="w-fit cursor-pointer py-1.5 text-sm text-tenue hover:text-tinta">
            Ver datos<span className="sr-only"> del paso {paso.orden}</span>
          </summary>
          <div className="mt-1 grid gap-2">
            {paso.entrada && <Datos titulo="Entrada" valor={paso.entrada} />}
            {paso.resultado && <Datos titulo="Resultado" valor={paso.resultado} />}
          </div>
        </details>
      </div>
    </li>
  )
}

function Datos({ titulo, valor }: { titulo: string; valor: object }) {
  return (
    <div>
      <p className="text-xs font-semibold text-tenue">{titulo}</p>
      <pre className="mt-1 rounded-lg border border-linea bg-panel p-3 text-xs break-words whitespace-pre-wrap">
        {JSON.stringify(valor, null, 2)}
      </pre>
    </div>
  )
}
