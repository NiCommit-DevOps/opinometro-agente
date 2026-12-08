import type { HTMLAttributes } from 'react'

export function Card({ className = '', ...resto }: HTMLAttributes<HTMLDivElement>) {
  return <div className={`rounded-xl border border-linea bg-panel p-5 ${className}`} {...resto} />
}
