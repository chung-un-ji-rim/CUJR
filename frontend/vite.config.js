import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'
import { VitePWA } from 'vite-plugin-pwa'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    vueDevTools(),
    // PWA: 휴대폰 홈 화면에 설치되는 앱. 서비스 워커는 빌드 결과(dist)에서만 동작한다.
    VitePWA({
      registerType: 'autoUpdate', // 새 버전을 배포하면 다음 방문 때 자동으로 갱신
      // manifest를 쿠키와 함께 요청한다. ngrok 무료 경고 화면을 통과한 쿠키가 없으면
      // manifest 대신 경고 화면 HTML이 와서 앱 설치가 안 된다.
      useCredentials: true,
      includeAssets: ['favicon.ico', 'apple-touch-icon.png'],
      manifest: {
        name: '청운지림',
        short_name: '청운지림',
        description: '청운지림 지식 공유 기록',
        lang: 'ko',
        start_url: '/home',
        scope: '/',
        display: 'standalone',
        background_color: '#f8fafc',
        theme_color: '#03478d',
        icons: [
          { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: '/maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        // 화면 코드만 미리 저장. 글꼴(1000개 이상, 약 28MB)은 쓸 때 받아서 저장한다.
        globPatterns: ['**/*.{js,css,html,ico,png,svg}'],
        navigateFallback: '/index.html',
        // 화면과 API가 같은 주소라서, 로그인 이동(/auth/google)이 앱 화면으로 바뀌지 않게
        navigateFallbackDenylist: [/^\/api\//, /^\/auth\//],
        cleanupOutdatedCaches: true,
        runtimeCaching: [
          {
            urlPattern: ({ request, sameOrigin }) => sameOrigin && request.destination === 'font',
            handler: 'CacheFirst',
            options: {
              cacheName: 'fonts',
              expiration: { maxEntries: 400, maxAgeSeconds: 60 * 60 * 24 * 365 },
            },
          },
        ],
        // API(/api, /auth)는 여기에 넣지 않아 캐시되지 않는다: 글·로그인 정보는 항상 서버에서 새로 받는다.
      },
    }),
  ],
  // 빌드 결과를 확인하는 서버(`npm run preview`).
  // 화면과 API를 한 주소로 묶는다 (로그인 쿠키가 SameSite=Lax라 같은 주소여야 전달됨)
  preview: {
    // changeOrigin: false → Host(접속한 주소)를 그대로 넘겨야 Flask가 구글 콜백 주소를 그 주소로 만든다
    proxy: {
      '/api': { target: 'http://localhost:5000', changeOrigin: false },
      '/auth': { target: 'http://localhost:5000', changeOrigin: false },
    },
    // localhost가 아닌 주소로 열 때 허용할 도메인 (외부 공개용 터널). 터널을 안 쓰면 지워도 된다.
    allowedHosts: ['.ngrok-free.app', '.ngrok-free.dev', '.ngrok.app', '.devtunnels.ms'],
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
})
