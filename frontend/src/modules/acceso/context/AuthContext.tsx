import { type ReactNode, useCallback, useEffect, useState } from 'react'
import { mutate } from 'swr'
import { mensajeDeError } from '@/core/api/error-handler'
import { alVencerSesion } from '@/core/api/http-client'
import { guardarToken, leerToken } from '@/core/api/token'
import { AuthContext, type EstadoSesion } from '../hooks/useAuth'
import { iniciarSesion, obtenerMiUsuario } from '../services/acceso'

/** Los datos en caché son de quien inició sesión: no debe verlos el siguiente usuario. */
const vaciarCache = () => mutate(() => true, undefined, { revalidate: false })

const estadoInicial = (): EstadoSesion => ({ tipo: leerToken() ? 'cargando' : 'cerrada' })

export function AuthProvider({ children }: { children: ReactNode }) {
  const [sesion, setSesion] = useState(estadoInicial)

  const cerrar = useCallback((aviso?: string) => {
    sessionStorage.clear() // el token y la conversación con el agente
    void vaciarCache()
    setSesion({ tipo: 'cerrada', aviso })
  }, [])

  useEffect(() => {
    alVencerSesion(() => cerrar('Tu sesión venció. Vuelve a ingresar.'))
  }, [cerrar])

  // Al recargar la página, recupera al usuario con el token guardado.
  const cargando = sesion.tipo === 'cargando'
  useEffect(() => {
    if (!cargando) return
    let vigente = true
    obtenerMiUsuario().then(
      (usuario) => {
        if (vigente) setSesion({ tipo: 'iniciada', usuario })
      },
      (error: unknown) => {
        // Si el token ya no está, fue un 401 y la sesión se cerró arriba.
        if (vigente && leerToken()) setSesion({ tipo: 'sin_conexion', mensaje: mensajeDeError(error) })
      },
    )
    return () => {
      vigente = false
    }
  }, [cargando])

  async function ingresar(correo: string, contrasena: string) {
    cerrar() // por si quedaron datos de otro usuario
    const { token, usuario } = await iniciarSesion(correo, contrasena)
    guardarToken(token)
    setSesion({ tipo: 'iniciada', usuario })
  }

  return (
    <AuthContext
      value={{ sesion, ingresar, salir: () => cerrar(), reintentar: () => setSesion({ tipo: 'cargando' }) }}
    >
      {children}
    </AuthContext>
  )
}
