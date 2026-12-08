import { type TextareaHTMLAttributes, useId } from 'react'

interface Props extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  etiqueta: string
  ocultarEtiqueta?: boolean
}

export function Textarea({ etiqueta, ocultarEtiqueta = false, className = '', ...resto }: Props) {
  const id = useId()
  return (
    <div className="grid min-w-0 flex-1 gap-1.5">
      <label htmlFor={id} className={ocultarEtiqueta ? 'sr-only' : 'text-sm font-semibold'}>
        {etiqueta}
      </label>
      <textarea
        id={id}
        className={`field-sizing-content resize-none rounded-lg border border-linea bg-fondo px-3 py-2.5 placeholder:text-tenue hover:border-tenue read-only:opacity-60 disabled:opacity-60 ${className}`}
        {...resto}
      />
    </div>
  )
}
