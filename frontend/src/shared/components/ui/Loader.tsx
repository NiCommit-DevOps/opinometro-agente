/** Con `texto` avisa también a los lectores de pantalla; sin él, es decorativo. */
export function Loader({ texto }: { texto?: string }) {
  const circulo = (
    <span
      aria-hidden="true"
      className="inline-block size-4 animate-spin rounded-full border-2 border-current border-t-transparent"
    />
  )
  if (!texto) return circulo
  return (
    <p role="status" className="flex items-center gap-2 text-sm text-tenue">
      {circulo}
      {texto}
    </p>
  )
}
