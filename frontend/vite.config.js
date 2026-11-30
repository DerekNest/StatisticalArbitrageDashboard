import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The API runs on :8000; proxying keeps the browser on one origin in dev.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': process.env.DASHBOARD_API_URL || 'http://localhost:8000' },
  },
})
