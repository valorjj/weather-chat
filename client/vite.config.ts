import { defineConfig } from 'vitest/config';

// 개발 서버가 붙을 백엔드. 기본은 8080(실서비스 포트), 데모(tools/demo_server.py)는 WC_DEV_BACKEND=127.0.0.1:8081
const backend = (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env.WC_DEV_BACKEND ?? '127.0.0.1:8080';

export default defineConfig({
  plugins: [
    {
      // 개발 서버에서도 운영처럼 /about·/board 로 페이지를 연다(서버는 static.py 가 같은 일을 한다)
      name: 'page-routes',
      configureServer(server) {
        server.middlewares.use((req: { url?: string }, _res, next) => {
          if (req.url === '/about' || req.url === '/about/' || req.url?.startsWith('/about?')) req.url = '/about.html';
          // 건의함(ADR-121): /board → board.html (/api/board 는 건드리지 않는다)
          if (req.url === '/board' || req.url === '/board/' || req.url?.startsWith('/board?')) req.url = '/board.html';
          next();
        });
      },
    },
  ],
  build: {
    // Phaser(약 1.2MB)는 거의 안 바뀌므로 앱 코드와 분리해 브라우저 캐시를 재사용한다(ADR-038)
    rollupOptions: {
      // 다중 페이지: 광장(index.html) + 구조 소개(about.html, ADR-039) + 건의함(board.html, ADR-121). Phaser는 광장만 쓴다
      input: { main: 'index.html', about: 'about.html', board: 'board.html' },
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
