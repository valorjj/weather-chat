import { defineConfig } from 'vitest/config';

// 개발 서버가 붙을 백엔드. 기본은 8080(실서비스 포트), 데모(tools/demo_server.py)는 WC_DEV_BACKEND=127.0.0.1:8081
const backend = (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env.WC_DEV_BACKEND ?? '127.0.0.1:8080';

export default defineConfig({
  build: {
    // Phaser(약 1.2MB)는 거의 안 바뀌므로 앱 코드와 분리해 브라우저 캐시를 재사용한다(ADR-038)
    rollupOptions: {
      output: {
        manualChunks: (id: string) => (id.includes('node_modules/phaser') ? 'phaser' : undefined),
      },
    },
    chunkSizeWarningLimit: 1300,
  },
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
