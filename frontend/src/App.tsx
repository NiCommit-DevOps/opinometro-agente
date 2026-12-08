import { Route, Routes } from 'react-router'
import { ProtectedRoute, RedirigirAlInicio } from '@/modules/acceso/components/ProtectedRoute'
import { LoginPage } from '@/modules/acceso/pages/LoginPage/LoginPage.view'
import { ChatProvider } from '@/modules/agente/context/ChatContext'
import { AprobacionesPage } from '@/modules/agente/pages/AprobacionesPage/AprobacionesPage.view'
import { ChatPage } from '@/modules/agente/pages/ChatPage/ChatPage.view'
import { CasosPage } from '@/modules/casos/pages/CasosPage/CasosPage.view'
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
          <Route path="/casos" element={<CasosPage />} />
          <Route path="/ejecuciones/:id" element={<EnConstruccion titulo="Traza" />} />
          <Route element={<ProtectedRoute rol="ADMIN" />}>
            <Route path="/aprobaciones" element={<AprobacionesPage />} />
          </Route>
        </Route>
        <Route path="*" element={<RedirigirAlInicio />} />
      </Route>
    </Routes>
  )
}
