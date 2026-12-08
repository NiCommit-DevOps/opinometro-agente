import axios, { type AxiosInstance } from 'axios'
import { borrarToken, leerToken } from './token'

const SEGUNDO = 1000

let alVencer = () => {}

/** Define qué hacer cuando un servicio rechaza el token (401). */
export function alVencerSesion(accion: () => void) {
  alVencer = accion
}

function crearCliente(baseURL: string, timeout: number): AxiosInstance {
  const cliente = axios.create({ baseURL, timeout })

  cliente.interceptors.request.use((config) => {
    const token = leerToken()
    if (token) config.headers.Authorization = `Bearer ${token}`
    return config
  })

  cliente.interceptors.response.use(undefined, (error: unknown) => {
    // Solo si la petición llevaba token: un 401 del login es una contraseña incorrecta.
    if (axios.isAxiosError(error) && error.response?.status === 401 && error.config?.headers.Authorization) {
      borrarToken()
      alVencer()
    }
    return Promise.reject(error)
  })

  return cliente
}

export const backend = crearCliente(import.meta.env.VITE_BACKEND_URL ?? 'http://127.0.0.1:8000', 15 * SEGUNDO)

// El agente encadena varias llamadas a Gemini: puede tardar.
export const agente = crearCliente(import.meta.env.VITE_AGENTE_URL ?? 'http://127.0.0.1:8001', 300 * SEGUNDO)
