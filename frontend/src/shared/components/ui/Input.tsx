import { type InputHTMLAttributes, useId } from 'react'

interface Props extends InputHTMLAttributes<HTMLInputElement> {
  etiqueta: string
}

export function Input({ etiqueta, className = '', ...resto }: Props) {
  const id = useId()
  return (
    <div className="grid gap-1.5">
      <label htmlFor={id} className="text-sm font-semibold">
        {etiqueta}
      </label>
      <input
        id={id}
        className={`min-h-11 rounded-lg border border-linea bg-fondo px-3 hover:border-tenue ${className}`}
        {...resto}
      />
    </div>
  )
}
