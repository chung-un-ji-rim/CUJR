// PWA 설치 상태. main.js에서 가장 먼저 import해서,
// 화면이 뜨기 전에 브라우저가 보내는 beforeinstallprompt 이벤트를 놓치지 않게 한다.
import { ref } from 'vue'

const ua = navigator.userAgent

// 이미 설치된 앱으로 실행 중인지 (iOS Safari는 navigator.standalone)
export const isInstalled = ref(
  window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true,
)

// Chrome·Edge·삼성 인터넷이 설치 가능하다고 판단하면 채워진다
export const installPrompt = ref(null)

// iPadOS는 데스크톱 Safari처럼 Macintosh로 표시되므로 터치 지원으로 구분
export const isIOS =
  /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)

// 카카오톡·인스타그램 등 앱 안의 브라우저는 설치를 지원하지 않는다
export const isInAppBrowser = /KAKAOTALK|Instagram|FBAN|FBAV|NAVER\(inapp|Line\//i.test(ua)

window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault() // 브라우저 기본 배너 대신 앱의 설치 버튼으로 띄운다
  installPrompt.value = event
})

window.addEventListener('appinstalled', () => {
  installPrompt.value = null
  isInstalled.value = true
})

// 설치 창을 띄운다. 띄울 수 없으면 false
export async function promptInstall() {
  const event = installPrompt.value
  if (!event) return false

  installPrompt.value = null // 한 이벤트는 한 번만 쓸 수 있다
  await event.prompt()
  await event.userChoice
  return true
}
