import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/tests/setup.ts'],
    provider: 'v6',
    include: ['src/**/*.{test,spec}.{ts,tsx}'],
  },
})