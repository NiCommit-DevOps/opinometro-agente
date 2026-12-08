import type { HTMLAttributes } from 'react'

export function Card({ className = '', ...resto }: HTMLAttributes<HTMLDivElement>) {
  return <div className={`rounded-xl border border-linea bg-[#11191d] p-6 md:p-7 ${className}`} {...resto} />
}
