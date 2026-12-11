import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    // Permite abrir a interface pelo link do Codespace.
    allowedHosts: ['.app.github.dev'],
    // Tudo que começa com /api vai para a API Python na porta 8000.
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        rewrite: (caminho) => caminho.replace(/^\/api/, ''),
      },
    },
  },
});