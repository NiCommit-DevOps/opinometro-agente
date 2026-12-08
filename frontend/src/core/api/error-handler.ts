import axios from 'axios'

const GENERICO = 'Ocurrió un error inesperado. Inténtalo de nuevo.'

/** Los tres formatos de error que responden el backend y el agente. */
interface CuerpoDeError {
  detail?: string | { msg: string }[]
  detalles?: { mensaje: string }[]
}

/** Convierte cualquier error en un mensaje que el usuario entienda. */
export function mensajeDeError(error: unknown, servicio = 'el servicio'): string {
  if (!axios.isAxiosError<CuerpoDeError>(error)) return GENERICO
  if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
    return 'El servicio tardó demasiado en responder. Inténtalo de nuevo.'
  }
  if (!error.response) return `No se pudo conectar con ${servicio}. Comprueba que esté encendido.`
  // El detalle de un 500 es técnico: no le sirve al usuario.
  if (error.response.status === 500) return GENERICO

  const cuerpo = error.response.data
  if (typeof cuerpo?.detail === 'string') return cuerpo.detail
  if (Array.isArray(cuerpo?.detail)) return cuerpo.detail[0]?.msg ?? GENERICO
  return cuerpo?.detalles?.[0]?.mensaje ?? GENERICO
}
