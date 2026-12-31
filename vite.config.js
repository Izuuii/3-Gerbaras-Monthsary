import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default function config() {
  return defineConfig({
    plugins: [react()],
    base: './',
    server: { host: true },
    build: { chunkSizeWarningLimit: 2000 },
  })
}
