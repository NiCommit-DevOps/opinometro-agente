import { Route, Routes } from 'react-router'
import { ProtectedRoute, RedirigirAlInicio } from '@/modules/acceso/components/ProtectedRoute'
import { LoginPage } from '@/modules/acceso/pages/LoginPage/LoginPage.view'
import { ChatProvider } from '@/modules/agente/context/ChatContext'
import { ChatPage } from '@/modules/agente/pages/ChatPage/ChatPage.view'
import { AnalisisPage } from '@/modules/opinometro/pages/AnalisisPage/AnalisisPage.view'
import { ProtectedLayout } from '@/shared/components/layout/ProtectedLayout'
import { EnConstruccion } from '@/shared/components/ui/EnConstruccion'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<ProtectedRoute />}>
        <Route
          element={
            <ChatProvider>
              <ProtectedLayout />
            </ChatProvider>
          }
        >
          <Route path="/agente" element={<ChatPage />} />
          <Route path="/analisis" element={<AnalisisPage />} />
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
