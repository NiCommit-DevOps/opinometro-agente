import type { KeyboardEvent, SubmitEvent } from 'react'
import { Button } from '@/shared/components/ui/Button'
import { Textarea } from '@/shared/components/ui/Textarea'
import { useChat } from '../../hooks/useChat'
import { LARGO_MAXIMO } from '../../models/mensaje'
import { TarjetaClasificacion } from './TarjetaClasificacion'

/** Donde se escribe al agente, con el estado de la conversación. */
export function Redactor() {
  const { clasificacion, casoId, cargando, enviando, esperaDecision, error, borrador, setBorrador, enviar } = useChat()
  const bloqueado = cargando || enviando || esperaDecision

  function alEnviar(evento: SubmitEvent) {
    evento.preventDefault()
    void enviar()
  }

  /** Enter envía; Mayús + Enter agrega una línea. */
  function alPresionarTecla(evento: KeyboardEvent) {
    if (evento.key !== 'Enter' || evento.shiftKey || evento.nativeEvent.isComposing) return
    evento.preventDefault()
    void enviar()
  }

  return (
    <div className="grid gap-3">
      {clasificacion && <TarjetaClasificacion clasificacion={clasificacion} casoId={casoId} />}
      {esperaDecision && (
        <p role="status" className="text-sm text-ambar">
          Esta conversación espera la decisión de un administrador. Para atender otra reseña, empieza una nueva.
        </p>
      )}
      {error && (
        <p role="alert" className="text-sm text-coral">
          {error}
        </p>
      )}
      <form onSubmit={alEnviar} className="flex items-end gap-3">
        <Textarea
          etiqueta="Mensaje para el agente"
          ocultarEtiqueta
          placeholder="Escribe un mensaje"
          rows={1}
          maxLength={LARGO_MAXIMO}
          disabled={cargando || esperaDecision}
          readOnly={enviando}
          value={borrador}
          onChange={(evento) => setBorrador(evento.target.value)}
          onKeyDown={alPresionarTecla}
          className="max-h-48 min-h-11"
        />
        <Button type="submit" cargando={enviando} disabled={bloqueado || !borrador.trim()}>
          Enviar
        </Button>
      </form>
      <p className="text-xs text-tenue">
        {borrador.length >= LARGO_MAXIMO * 0.9
          ? `${borrador.length} de ${LARGO_MAXIMO} caracteres`
          : 'Si es un reclamo, agrega el código de reserva, por ejemplo R-102.'}
      </p>
    </div>
  )
}
