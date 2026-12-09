import { defineConfig } from 'vitest/config';

// 개발 서버가 붙을 백엔드. 기본은 8080(실서비스 포트), 데모(tools/demo_server.py)는 WC_DEV_BACKEND=127.0.0.1:8081
const backend = (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env.WC_DEV_BACKEND ?? '127.0.0.1:8080';

export default defineConfig({
  server: {
    port: 5173,
    proxy: {
      '/api': { target: `http://${backend}`, changeOrigin: true },
      '/ws': { target: `ws://${backend}`, ws: true },
    },
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
  },
});
