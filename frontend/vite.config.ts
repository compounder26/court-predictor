import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const backendPort = Number(process.env.COURT_PREDICTOR_PORT ?? '8765');
if (!Number.isInteger(backendPort) || backendPort < 1024 || backendPort > 65535) {
  throw new Error('COURT_PREDICTOR_PORT must be a port between 1024 and 65535.');
}

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': `http://127.0.0.1:${backendPort}` } },
  build: { chunkSizeWarningLimit: 800 },
});
