import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// GitHub Pages: https://<kullanici>.github.io/mobilya-tanitim/
export default defineConfig({
  base: '/mobilya-tanitim/',
  plugins: [react()],
})
