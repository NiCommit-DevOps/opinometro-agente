import { type ReactNode, useEffect, useId, useRef } from 'react'

interface Props {
  titulo: string
  alCerrar: () => void
  children: ReactNode
}

/** Usa <dialog>: el navegador maneja el foco y la tecla Escape. Se muestra mientras esté montado. */
export function Modal({ titulo, alCerrar, children }: Props) {
  const dialogo = useRef<HTMLDialogElement>(null)
  const idTitulo = useId()

  useEffect(() => {
    const elemento = dialogo.current
    elemento?.showModal()
    return () => elemento?.close()
  }, [])

  return (
    <dialog
      ref={dialogo}
      aria-labelledby={idTitulo}
      onCancel={(evento) => {
        evento.preventDefault()
        alCerrar()
      }}
      className="m-auto w-[min(32rem,calc(100vw-2rem))] rounded-xl border border-linea bg-panel p-6 text-tinta backdrop:bg-black/60"
    >
      <h2 id={idTitulo} className="mb-4 text-lg font-bold">
        {titulo}
      </h2>
      {children}
    </dialog>
  )
}
