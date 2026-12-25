import { readdirSync, readFileSync } from 'node:fs'
import { Agent } from 'node:http'
import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'
import { VitePWA } from 'vite-plugin-pwa'

// 프리뷰 서버가 백엔드로 넘길 때 연결을 재사용한다. 요청마다 새 연결을 열면 접속이 몰릴 때
// 백엔드가 연결을 거부해 502가 난다. maxSockets를 넘는 요청은 실패하지 않고 차례를 기다린다.
// timeout은 백엔드(waitress)가 쉬는 연결을 끊는 120초보다 짧아야 한다.
const backendAgent = new Agent({ keepAlive: true, maxSockets: 64, timeout: 60_000 })
const backendProxy = { target: 'http://localhost:5000', changeOrigin: false, agent: backendAgent }

const manifest = {
  name: '청운지림',
  short_name: '청운지림',
  description: '청운지림 지식 공유 기록',
  lang: 'ko',
  id: '/home', // 스킨마다 manifest 주소가 달라도 같은 앱으로 알아보게 한다. 바꾸지 말 것
  start_url: '/home',
  scope: '/',
  display: 'standalone',
  // 앱이 뜨는 동안의 색이자 안드로이드 아래쪽 바의 색. 실제로는 아래 skinManifests가 만든 스킨별 값을 쓴다
  background_color: '#ffffff',
  theme_color: '#ffffff',
  icons: [
    { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
    { src: '/icon-512.png', sizes: '512x512', type: 'image/png' },
    { src: '/maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
  ],
}

// 안드로이드는 설치된 앱의 아래쪽 바(홈·뒤로가기)를 페이지가 아니라 manifest의 색으로 칠한다.
// 그래서 스킨·밝기마다 상단바 색을 넣은 manifest를 만들고, src/theme.js가 고른 스킨의 것을 연결한다.
// 색은 스킨 CSS의 --color-surface에서 읽으므로 스킨을 추가할 때 따로 할 일은 없다.
function skinManifests() {
  const read = (path) => readFileSync(new URL(path, import.meta.url), 'utf8')
  return {
    name: 'skin-manifests',
    apply: 'build',
    generateBundle() {
      // theme.css에는 라이트 값, 다크 값 순서로 나온다
      const [light, dark] = [
        ...read('./src/assets/theme.css').matchAll(/--color-surface:\s*(#\w+)/g),
      ].map((match) => match[1])
      const colors = { default: [light, dark] }

      for (const file of readdirSync(new URL('./src/skins/', import.meta.url))) {
        if (!file.endsWith('.css') || file.startsWith('_')) continue
        const match = read(`./src/skins/${file}`).match(
          /--color-surface:\s*light-dark\(\s*(#\w+)\s*,\s*(#\w+)\s*\)/,
        )
        if (!match) this.warn(`${file}: --color-surface를 읽지 못해 아래쪽 바는 기본 색을 씁니다`)
        colors[file.slice(0, -4)] = match ? match.slice(1) : [light, dark]
      }

      for (const [id, pair] of Object.entries(colors)) {
        ;['light', 'dark'].forEach((mode, index) => {
          this.emitFile({
            type: 'asset',
            fileName: `manifests/${id}-${mode}.webmanifest`,
            source: JSON.stringify({
              ...manifest,
              theme_color: pair[index],
              background_color: pair[index],
            }),
          })
        })
      }
    },
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    vueDevTools(),
    skinManifests(),
    // PWA: 휴대폰 홈 화면에 설치되는 앱. 서비스 워커는 빌드 결과(dist)에서만 동작한다.
    VitePWA({
      registerType: 'autoUpdate', // 새 버전을 배포하면 다음 방문 때 자동으로 갱신
      // manifest를 쿠키와 함께 요청한다. ngrok 무료 경고 화면을 통과한 쿠키가 없으면
      // manifest 대신 경고 화면 HTML이 와서 앱 설치가 안 된다.
      useCredentials: true,
      includeAssets: ['favicon.ico', 'apple-touch-icon.png'],
      manifest,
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
      '/api': backendProxy,
      '/auth': backendProxy,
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
