import { type ReactNode, useEffect, useState } from 'react'
import { mensajeDeError } from '@/core/api/error-handler'
import { alVencerSesion } from '@/core/api/http-client'
import { guardarToken, leerToken } from '@/core/api/token'
import { AuthContext, type EstadoSesion } from '../hooks/useAuth'
import { abrirSesion } from '../services/acceso'

const estadoInicial = (): EstadoSesion => ({ tipo: leerToken() ? 'iniciada' : 'cargando' })

/** Abre la sesión sola: los servicios piden un token, pero el usuario no escribe nada. */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [sesion, setSesion] = useState(estadoInicial)

  useEffect(() => {
    alVencerSesion(() => setSesion({ tipo: 'sin_conexion', mensaje: 'La sesión venció. Pulsa Reintentar para seguir.' }))
  }, [])

  const cargando = sesion.tipo === 'cargando'
  useEffect(() => {
    if (!cargando) return
    let vigente = true
    abrirSesion().then(
      (token) => {
        if (!vigente) return
        guardarToken(token)
        setSesion({ tipo: 'iniciada' })
      },
      (error: unknown) => {
        if (vigente) setSesion({ tipo: 'sin_conexion', mensaje: mensajeDeError(error, 'el backend') })
      },
    )
    return () => {
      vigente = false
    }
  }, [cargando])

  return <AuthContext value={{ sesion, reintentar: () => setSesion({ tipo: 'cargando' }) }}>{children}</AuthContext>
}
