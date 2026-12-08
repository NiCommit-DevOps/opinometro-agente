export interface Caso {
  id: number
  codigo_reserva: string
  probabilidad: number
  resumen: string
  creado_en: string
  descuento: number | null
}

export interface Compensacion {
  porcentaje: number
  motivo: string
  aprobado_por: string
  creado_en: string
}

export interface CasoDetalle extends Caso {
  resena: string
  sentimiento: string
  registrado_por: string
  compensacion: Compensacion | null
}
