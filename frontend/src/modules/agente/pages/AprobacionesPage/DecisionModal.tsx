import { type SubmitEvent, useState } from 'react'
import { Button } from '@/shared/components/ui/Button'
import { Input } from '@/shared/components/ui/Input'
import { Modal } from '@/shared/components/ui/Modal'
import { Textarea } from '@/shared/components/ui/Textarea'
import {
  type Aprobacion,
  type Decision,
  DESCUENTO_MAXIMO,
  DESCUENTO_MINIMO,
  type TipoDecision,
} from '../../models/aprobacion'

const TEXTOS: Record<TipoDecision, { titulo: string; boton: string }> = {
  aprobar: { titulo: 'Aprobar descuento', boton: 'Aprobar' },
  corregir: { titulo: 'Corregir descuento', boton: 'Aplicar corrección' },
  rechazar: { titulo: 'Rechazar descuento', boton: 'Rechazar' },
}

interface Props {
  aprobacion: Aprobacion
  tipo: TipoDecision
  enviando: boolean
  error: string | null
  alConfirmar: (decision: Decision) => void
  alCerrar: () => void
}

export function DecisionModal({ aprobacion, tipo, enviando, error, alConfirmar, alCerrar }: Props) {
  const propuesto = aprobacion.accion.entrada.porcentaje
  const [porcentaje, setPorcentaje] = useState(String(propuesto))
  const [motivo, setMotivo] = useState('')
  const { titulo, boton } = TEXTOS[tipo]

  function enviar(evento: SubmitEvent) {
    evento.preventDefault()
    if (tipo === 'aprobar') alConfirmar({ decision: tipo })
    else if (tipo === 'rechazar') alConfirmar({ decision: tipo, motivo: motivo.trim() })
    else alConfirmar({ decision: tipo, porcentaje: Number(porcentaje), motivo: motivo.trim() })
  }

  return (
    <Modal titulo={titulo} alCerrar={alCerrar}>
      <form onSubmit={enviar} className="grid gap-4">
        <p className="text-tenue">
          {tipo === 'rechazar'
            ? `No se aplicará el ${propuesto} % al caso ${aprobacion.caso_id}, y el agente responderá sin descuento.`
            : `El agente propuso un ${propuesto} % para el caso ${aprobacion.caso_id}. Una vez aplicado, no se puede deshacer.`}
        </p>
        {tipo === 'corregir' && (
          <Input
            etiqueta={`Porcentaje (de ${DESCUENTO_MINIMO} a ${DESCUENTO_MAXIMO})`}
            type="number"
            min={DESCUENTO_MINIMO}
            max={DESCUENTO_MAXIMO}
            step={1}
            required
            readOnly={enviando}
            value={porcentaje}
            onChange={(evento) => setPorcentaje(evento.target.value)}
          />
        )}
        {tipo !== 'aprobar' && (
          <Textarea
            etiqueta="Motivo"
            rows={3}
            maxLength={500}
            required
            readOnly={enviando}
            value={motivo}
            onChange={(evento) => setMotivo(evento.target.value)}
          />
        )}
        {error && (
          <p role="alert" className="text-sm text-coral">
            {error}
          </p>
        )}
        <div className="flex flex-wrap justify-end gap-3">
          <Button variante="secundario" disabled={enviando} onClick={alCerrar}>
            Cancelar
          </Button>
          <Button
            type="submit"
            variante={tipo === 'rechazar' ? 'peligro' : 'primario'}
            cargando={enviando}
            disabled={tipo !== 'aprobar' && !motivo.trim()}
          >
            {enviando ? 'El agente está respondiendo…' : boton}
          </Button>
        </div>
      </form>
    </Modal>
  )
}
