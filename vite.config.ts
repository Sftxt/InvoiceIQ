
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      '/api': {
        target: 'https://invoiceiq-cf1w.onrender.com',
        changeOrigin: true,
        secure: true,
      },
    },
  },
})
