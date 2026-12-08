import type { ReactNode } from 'react'

interface Props {
  antetitulo: string
  titulo: string
  /** El final del título, en cursiva. */
  enfasis: string
  /** Texto o botones, a la derecha. */
  children?: ReactNode
}

/** Título de pantalla, igual al de las secciones de la página principal. */
export function EncabezadoPagina({ antetitulo, titulo, enfasis, children }: Props) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-5">
      <div>
        <p className="mb-4 text-[11px] font-bold tracking-[2px] text-menta uppercase">{antetitulo}</p>
        <h1 className="text-[clamp(35px,4vw,55px)]">
          {titulo} <em>{enfasis}</em>
        </h1>
      </div>
      {children && <div className="text-[13px] leading-relaxed text-tenue">{children}</div>}
    </div>
  )
}
