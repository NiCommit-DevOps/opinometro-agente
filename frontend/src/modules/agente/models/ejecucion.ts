import type { Estado, Ruta } from './mensaje'

interface PasoBase {
  orden: number
  nombre: string
  nivel: string | null
  duracion_ms: number | null
  creado_en: string
}

type Datos = Record<string, unknown>

/** Cada tipo de paso guarda datos distintos. */
export type Paso = PasoBase &
  (
    | { tipo: 'RUTA'; entrada: null; resultado: { destino: Ruta; confianza: number; motivo: string } }
    | { tipo: 'HERRAMIENTA'; entrada: Datos | null; resultado: Datos & { error?: string } }
    | { tipo: 'PAUSA'; entrada: { porcentaje: number; motivo: string }; resultado: null }
    | {
        tipo: 'DECISION_HUMANA'
        entrada: null
        resultado: { motivo_del_administrador?: string; porcentaje_aplicado?: number }
      }
    | { tipo: 'ERROR'; entrada: null; resultado: { error: string } }
  )

export type TipoPaso = Paso['tipo']

/** Lo que hizo el agente para atender un mensaje. */
export interface Traza {
  id: number
  mensaje: string
  ruta: Ruta | null
  estado: Estado
  respuesta: string | null
  tokens_entrada: number
  tokens_salida: number
  costo_usd: number
  creada_en: string
  pasos: Paso[]
}
