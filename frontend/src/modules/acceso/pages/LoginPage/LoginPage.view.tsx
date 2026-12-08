import fondo from '@opinometro/assets/stay-hero.png'
import { Button } from '@/shared/components/ui/Button'
import { Card } from '@/shared/components/ui/Card'
import { Marca } from '@/shared/components/layout/Marca'
import { Input } from '@/shared/components/ui/Input'
import { RedirigirAlInicio } from '../../components/ProtectedRoute'
import { useLoginPage } from './LoginPage'

export function LoginPage() {
  const { sesion, correo, setCorreo, contrasena, setContrasena, enviando, error, aviso, enviar } = useLoginPage()

  if (sesion.tipo === 'iniciada') return <RedirigirAlInicio />

  return (
    <main className="relative isolate grid min-h-dvh place-items-center p-4">
      <img src={fondo} alt="" className="absolute inset-0 -z-10 size-full object-cover opacity-40" />
      <div className="w-full max-w-sm">
        <div className="mb-8">
          <Marca />
        </div>
        <Card>
          <h1 className="mb-2 text-[34px]">
            Te damos la <em>bienvenida.</em>
          </h1>
          <p className="mb-6 text-sm text-tenue">El agente es para el personal del hotel. Ingresa con tu cuenta.</p>
          <form onSubmit={enviar} className="grid gap-4">
            {aviso && (
              <p role="status" className="rounded-lg bg-ambar/10 px-3 py-2 text-sm text-ambar">
                {aviso}
              </p>
            )}
            <Input
              etiqueta="Correo"
              type="email"
              autoComplete="username"
              required
              maxLength={150}
              value={correo}
              onChange={(evento) => setCorreo(evento.target.value)}
            />
            <Input
              etiqueta="Contraseña"
              type="password"
              autoComplete="current-password"
              required
              maxLength={128}
              value={contrasena}
              onChange={(evento) => setContrasena(evento.target.value)}
            />
            {error && (
              <p role="alert" className="text-sm text-coral">
                {error}
              </p>
            )}
            <Button type="submit" cargando={enviando}>
              {enviando ? 'Ingresando…' : 'Ingresar'}
            </Button>
          </form>
        </Card>
      </div>
    </main>
  )
}
