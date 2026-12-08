import type { ButtonHTMLAttributes } from 'react'
import { Loader } from './Loader'

const VARIANTES = {
  primario: 'bg-menta text-fondo hover:bg-menta/85',
  secundario: 'border border-linea bg-relieve hover:border-tenue',
  peligro: 'border border-coral/60 text-coral hover:bg-coral/10',
}

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variante?: keyof typeof VARIANTES
  cargando?: boolean
}

export function Button({
  variante = 'primario',
  cargando = false,
  type = 'button',
  disabled,
  className = '',
  children,
  ...resto
}: Props) {
  return (
    <button
      type={type}
      disabled={disabled || cargando}
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-4 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${VARIANTES[variante]} ${className}`}
      {...resto}
    >
      {cargando && <Loader />}
      {children}
    </button>
  )
}
