import { formatearPorcentaje } from '@/shared/utils/formato'
import type { Paso, TipoPaso } from '../../models/ejecucion'
import { NOMBRE_RUTA, type Ruta } from '../../models/mensaje'

/** El patrón que demuestra cada paso. */
export const PATRON: Record<TipoPaso, string | null> = {
  RUTA: 'Router',
  HERRAMIENTA: 'Tool use',
  PAUSA: 'Human in the loop',
  DECISION_HUMANA: 'Human in the loop',
  ERROR: null,
}

const HERRAMIENTAS: Record<string, string> = {
  clasificar_sentimiento: 'Clasificó la reseña con el modelo del primer parcial',
  consultar_politica: 'Consultó las políticas del hotel',
  registrar_caso: 'Registró un caso',
  aplicar_compensacion: 'Aplicó el descuento',
  pedir_informacion: 'Pidió información',
}

const DECISIONES: Record<string, string> = {
  aprobar: 'El administrador aprobó el descuento',
  corregir: 'El administrador corrigió el descuento',
  rechazar: 'El administrador rechazó el descuento',
}

export const esFallo = (paso: Paso) =>
  paso.tipo === 'ERROR' || (paso.tipo === 'HERRAMIENTA' && paso.resultado.error !== undefined)

/** Explica un paso con palabras. */
export function describir(paso: Paso): { titulo: string; detalle?: string } {
  switch (paso.tipo) {
    case 'RUTA': {
      const { destino, confianza, motivo } = paso.resultado
      const eligio = `Eligió la ruta «${NOMBRE_RUTA[destino]}» con ${formatearPorcentaje(confianza)} de confianza`
      // Con poca confianza, atiende otro especialista.
      const atendio = paso.nombre === destino ? '' : `; por la duda, atendió «${NOMBRE_RUTA[paso.nombre as Ruta]}»`
      return { titulo: eligio + atendio, detalle: motivo }
    }
    case 'HERRAMIENTA':
      return paso.resultado.error === undefined
        ? { titulo: HERRAMIENTAS[paso.nombre] ?? 'Usó una herramienta' }
        : { titulo: 'La herramienta devolvió un error', detalle: paso.resultado.error }
    case 'PAUSA':
      return {
        titulo: `Propuso un descuento del ${paso.entrada.porcentaje} % y se detuvo hasta que decida un administrador`,
        detalle: paso.entrada.motivo,
      }
    case 'DECISION_HUMANA':
      return {
        titulo: DECISIONES[paso.nombre] ?? 'Decidió el administrador',
        detalle: paso.resultado.motivo_del_administrador,
      }
    case 'ERROR':
      return { titulo: 'Ocurrió un error', detalle: paso.resultado.error }
  }
}
