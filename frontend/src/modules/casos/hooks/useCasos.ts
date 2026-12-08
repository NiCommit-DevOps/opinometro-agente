import useSWR from 'swr'
import type { Caso, CasoDetalle } from '../models/caso'
import { listarCasos, obtenerCaso } from '../services/caso'

export const useCasos = () => useSWR<Caso[], unknown>('/casos', listarCasos)

export const useCaso = (id: number) => useSWR<CasoDetalle, unknown>(`/casos/${id}`, obtenerCaso)
