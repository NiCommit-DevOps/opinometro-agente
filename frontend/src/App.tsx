import { Navigate, Route, Routes } from 'react-router'
import { ProtectedLayout } from '@/shared/components/layout/ProtectedLayout'
import { EnConstruccion } from '@/shared/components/ui/EnConstruccion'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<EnConstruccion titulo="Iniciar sesión" />} />
      <Route element={<ProtectedLayout />}>
        <Route path="/agente" element={<EnConstruccion titulo="Agente" />} />
        <Route path="/analisis" element={<EnConstruccion titulo="Análisis" />} />
        <Route path="/aprobaciones" element={<EnConstruccion titulo="Aprobaciones" />} />
        <Route path="/casos" element={<EnConstruccion titulo="Casos" />} />
        <Route path="/ejecuciones/:id" element={<EnConstruccion titulo="Traza" />} />
      </Route>
      <Route path="*" element={<Navigate to="/agente" replace />} />
    </Routes>
  )
}
