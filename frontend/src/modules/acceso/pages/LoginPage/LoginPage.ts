import { type SubmitEvent, useState } from 'react'
import { mensajeDeError } from '@/core/api/error-handler'
import { useAuth } from '../../hooks/useAuth'

export function useLoginPage() {
  const { sesion, ingresar } = useAuth()
  const [correo, setCorreo] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function enviar(evento: SubmitEvent) {
    evento.preventDefault()
    if (enviando) return
    setEnviando(true)
    setError(null)
    try {
      await ingresar(correo, contrasena)
    } catch (fallo) {
      setError(mensajeDeError(fallo))
      setEnviando(false)
    }
  }

  const aviso = sesion.tipo === 'cerrada' && !error ? sesion.aviso : undefined
  return { sesion, correo, setCorreo, contrasena, setContrasena, enviando, error, aviso, enviar }
}
