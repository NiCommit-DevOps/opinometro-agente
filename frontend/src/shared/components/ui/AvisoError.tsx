import { Button } from './Button'

export function AvisoError({ mensaje, alReintentar }: { mensaje: string; alReintentar: () => void }) {
  return (
    <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-coral/10 px-4 py-3">
      <p className="text-sm text-coral">{mensaje}</p>
      <Button variante="secundario" onClick={alReintentar}>
        Reintentar
      </Button>
    </div>
  )
}
