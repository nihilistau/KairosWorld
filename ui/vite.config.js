import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Served by the gateway at /room/. `npm run dev` proxies the API to a running gateway.
// The gateway only takes writes from its own page, so the dev proxy speaks as that page.
const gateway = { target: 'http://127.0.0.1:8830', changeOrigin: true, headers: { origin: 'http://127.0.0.1:8830' } }

export default defineConfig({
  base: '/room/',
  plugins: [react()],
  server: { port: 5183, proxy: { '/v1': gateway, '/health': gateway } },
})
