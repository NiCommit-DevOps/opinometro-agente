import { Outlet, Route, Routes } from 'react-router'
import { ProtectedRoute, RedirigirAlInicio } from '@/modules/acceso/components/ProtectedRoute'
import { LoginPage } from '@/modules/acceso/pages/LoginPage/LoginPage.view'
import { ChatProvider } from '@/modules/agente/context/ChatContext'
import { AprobacionesPage } from '@/modules/agente/pages/AprobacionesPage/AprobacionesPage.view'
import { ChatPage } from '@/modules/agente/pages/ChatPage/ChatPage.view'
import { ChatEmbebido } from '@/modules/agente/pages/ChatEmbebido/ChatEmbebido.view'
import { TrazaPage } from '@/modules/agente/pages/TrazaPage/TrazaPage.view'
import { CasosPage } from '@/modules/casos/pages/CasosPage/CasosPage.view'
import { ProtectedLayout } from '@/shared/components/layout/ProtectedLayout'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<ProtectedRoute />}>
        <Route
          element={
            <ChatProvider>
              <Outlet />
            </ChatProvider>
          }
        >
          <Route path="/chat" element={<ChatEmbebido />} />
          <Route element={<ProtectedLayout />}>
            <Route path="/agente" element={<ChatPage />} />
            <Route path="/casos" element={<CasosPage />} />
            <Route path="/ejecuciones/:id" element={<TrazaPage />} />
            <Route element={<ProtectedRoute rol="ADMIN" />}>
              <Route path="/aprobaciones" element={<AprobacionesPage />} />
            </Route>
          </Route>
        </Route>
        <Route path="*" element={<RedirigirAlInicio />} />
      </Route>
    </Routes>
  )
}
