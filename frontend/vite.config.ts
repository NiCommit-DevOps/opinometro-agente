import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const ruta = (archivo: string) => fileURLToPath(new URL(archivo, import.meta.url))

export default defineConfig({
  // Dos páginas: la del primer parcial y la del agente, en React.
  appType: 'mpa',
  build: { rolldownOptions: { input: [ruta('./index.html'), ruta('./agente.html')] } },
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': ruta('./src'), '@opinometro': ruta('./opinometro') } },
  // strictPort: el agente solo acepta peticiones desde el puerto 5173.
  server: { host: '127.0.0.1', port: 5173, strictPort: true },
})
