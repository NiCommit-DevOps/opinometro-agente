import type { ReactNode } from 'react'

const TONOS = {
  neutro: 'bg-relieve text-tenue',
  positivo: 'bg-menta/15 text-menta',
  negativo: 'bg-coral/15 text-coral',
  aviso: 'bg-ambar/15 text-ambar',
}

export type Tono = keyof typeof TONOS

export function Badge({ tono = 'neutro', children }: { tono?: Tono; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${TONOS[tono]}`}>
      {children}
    </span>
  )
}
