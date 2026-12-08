/** El mismo logotipo de la página principal, a la que lleva. */
export function Marca() {
  return (
    <a href="/" target="_top" className="flex items-center gap-[9px] font-titulo text-[21px] font-extrabold tracking-[-1.3px] md:text-[25px]">
      <span aria-hidden="true" className="relative text-[38px] leading-none text-menta">
        o<span className="absolute -right-1 bottom-0 size-2 rounded-full bg-coral" />
      </span>
      opinómetro
    </a>
  )
}
