/** Página provisional: se reemplaza en F2 a F5. */
export function EnConstruccion({ titulo }: { titulo: string }) {
  return (
    <section className="p-6 md:p-10">
      <h1 className="text-2xl font-bold">{titulo}</h1>
      <p className="mt-2 text-tenue">Esta pantalla está en construcción.</p>
    </section>
  )
}
