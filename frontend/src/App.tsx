import { Route, Routes } from 'react-router'
import { ProtectedRoute, RedirigirAlInicio } from '@/modules/acceso/components/ProtectedRoute'
import { LoginPage } from '@/modules/acceso/pages/LoginPage/LoginPage.view'
import { ProtectedLayout } from '@/shared/components/layout/ProtectedLayout'
import { EnConstruccion } from '@/shared/components/ui/EnConstruccion'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<ProtectedLayout />}>
          <Route path="/agente" element={<EnConstruccion titulo="Agente" />} />
          <Route path="/analisis" element={<EnConstruccion titulo="Análisis" />} />
          <Route path="/casos" element={<EnConstruccion titulo="Casos" />} />
          <Route path="/ejecuciones/:id" element={<EnConstruccion titulo="Traza" />} />
          <Route element={<ProtectedRoute rol="ADMIN" />}>
            <Route path="/aprobaciones" element={<EnConstruccion titulo="Aprobaciones" />} />
          </Route>
        </Route>
        <Route path="*" element={<RedirigirAlInicio />} />
      </Route>
    </Routes>
  )
}
