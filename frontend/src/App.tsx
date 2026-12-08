import { Navigate, Outlet, Route, Routes } from 'react-router'
import { ProtectedRoute } from '@/modules/acceso/components/ProtectedRoute'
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
            <Route path="/aprobaciones" element={<AprobacionesPage />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/agente" replace />} />
      </Route>
    </Routes>
  )
}
