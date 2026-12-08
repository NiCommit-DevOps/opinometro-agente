const porcentaje = new Intl.NumberFormat('es', {
  style: 'percent',
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})

/** 0.988 → «98,8 %» */
export const formatearPorcentaje = (valor: number) => porcentaje.format(valor)
