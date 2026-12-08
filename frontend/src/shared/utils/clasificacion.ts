/** Con menos, la reseña queda para revisión humana. Es el mismo umbral que usa el agente. */
const UMBRAL = 0.7

export interface Clasificacion {
  sentimiento: string
  probabilidad: number
}

export const esConcluyente = ({ probabilidad }: Clasificacion) => probabilidad >= UMBRAL
