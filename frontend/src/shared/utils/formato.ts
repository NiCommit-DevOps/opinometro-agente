const porcentaje = new Intl.NumberFormat('es', {
  style: 'percent',
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})

/** 0.988 → «98,8 %» */
export const formatearPorcentaje = (valor: number) => porcentaje.format(valor)

const fecha = new Intl.DateTimeFormat('es', { dateStyle: 'medium', timeStyle: 'short' })

export const formatearFecha = (iso: string) => fecha.format(new Date(iso))

const numero = new Intl.NumberFormat('es')

export const formatearNumero = (valor: number) => numero.format(valor)

const costo = new Intl.NumberFormat('es', { minimumFractionDigits: 4, maximumFractionDigits: 4 })

/** Cada mensaje cuesta centavos: por eso usa cuatro decimales. */
export const formatearCosto = (usd: number) => `USD ${costo.format(usd)}`
