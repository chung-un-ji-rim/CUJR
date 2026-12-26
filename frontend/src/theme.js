// 화면 설정: 밝기 테마, 스킨, 글꼴. 모두 이 기기(브라우저)에만 저장된다.
// index.html의 인라인 스크립트도 같은 키로 첫 화면 깜빡임을 막으니, 키나 값을 바꾸면 둘 다 바꿀 것.
//  - 테마 색: assets/theme.css
//  - 스킨(꾸미기 테마): skins/ (추가 방법은 skins/README.md)
//  - 글꼴: assets/fonts.css

import { SKINS, DEFAULT_SKIN } from './skins'
import { loadSkinImages } from './skins/images'

const THEME_KEY = 'cj-theme'
const SKIN_KEY = 'cj-skin'
const FONT_KEY = 'cj-font'

// 'system' = OS 설정 따름
export const THEMES = ['system', 'light', 'dark']
// 'default' = 브라우저 기본 글꼴 (지금까지와 같음)
export const FONTS = ['default', 'pretendard', 'nanum-gothic', 'nanum-myeongjo', 'noto-sans-kr']

function readSetting(key, allowed, fallback) {
  try {
    const saved = localStorage.getItem(key)
    return allowed.includes(saved) ? saved : fallback
  } catch {
    return fallback
  }
}

// 기본값이면 속성과 저장값을 지우고, 아니면 <html>에 속성을 붙이고 저장한다
function applySetting(key, attribute, value, defaultValue) {
  if (value === defaultValue) {
    document.documentElement.removeAttribute(attribute)
  } else {
    document.documentElement.setAttribute(attribute, value)
  }

  try {
    if (value === defaultValue) localStorage.removeItem(key)
    else localStorage.setItem(key, value)
  } catch {
    // 저장 불가(사생활 보호 모드 등)여도 현재 화면에는 적용됨
  }
}

// 휴대폰의 상태 표시줄(시간·알림)과 아래쪽 바를 지금 테마의 상단바 색으로 맞춘다.
// 상단바가 투명한 스킨은 --color-browser-bar로 따로 정한다
export function syncBrowserColor() {
  // light-dark()가 섞인 변수라 실제 요소에 칠해서 계산된 색을 읽는다
  const probe = document.createElement('div')
  probe.style.backgroundColor = 'var(--color-browser-bar, var(--color-surface))'
  document.documentElement.append(probe)
  const color = getComputedStyle(probe).backgroundColor
  probe.remove()
  for (const meta of document.querySelectorAll('meta[name="theme-color"]')) meta.content = color

  // 아래쪽 바(홈·뒤로가기)는 앱 정보(manifest)의 색을 따른다. 설치된 앱에는 Chrome이 앱 정보를
  // 갱신한 뒤 다시 열 때 반영된다. 스킨별 파일은 vite.config.js가 빌드할 때만 만든다
  const link = document.querySelector('link[rel="manifest"]')
  if (import.meta.env.PROD && link) {
    const mode =
      getComputedStyle(document.documentElement).colorScheme === 'dark' ? 'dark' : 'light'
    const href = `/manifests/${getSkin()}-${mode}.webmanifest`
    if (link.getAttribute('href') !== href) link.setAttribute('href', href)
  }
}

// "시스템 설정"일 때 휴대폰의 다크 모드가 바뀌면 같이 바꾼다
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', syncBrowserColor)

export function getTheme() {
  return readSetting(THEME_KEY, THEMES, 'system')
}

export function setTheme(theme) {
  applySetting(THEME_KEY, 'data-theme', THEMES.includes(theme) ? theme : 'system', 'system')
  syncBrowserColor()
}

const SKIN_IDS = SKINS.map((skin) => skin.id)

export function getSkin() {
  return readSetting(SKIN_KEY, SKIN_IDS, DEFAULT_SKIN)
}

// 기본 테마도 CSS가 [data-skin]으로 적용되므로 다른 설정과 달리 속성을 항상 붙인다
export function applySkinAttribute(skin = getSkin()) {
  document.documentElement.setAttribute('data-skin', skin)
}

export function setSkin(skin) {
  skin = SKIN_IDS.includes(skin) ? skin : DEFAULT_SKIN
  loadSkinImages(skin)
  applySetting(SKIN_KEY, 'data-skin', skin, DEFAULT_SKIN)
  applySkinAttribute(skin)
  syncBrowserColor()
}

// 글꼴 CSS는 필요할 때만 불러온다. 한글 글꼴은 @font-face 선언만으로도 수백 KB라서
// 처음부터 전부 넣으면 기본 글꼴을 쓰는 사용자까지 모든 페이지에서 받아야 한다.
const FONT_LOADERS = {
  pretendard: () => import('pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css'),
  'nanum-gothic': () =>
    Promise.all([
      import('@fontsource/nanum-gothic/400.css'),
      import('@fontsource/nanum-gothic/700.css'),
      import('@fontsource/nanum-gothic/800.css'),
    ]),
  'nanum-myeongjo': () =>
    Promise.all([
      import('@fontsource/nanum-myeongjo/400.css'),
      import('@fontsource/nanum-myeongjo/700.css'),
      import('@fontsource/nanum-myeongjo/800.css'),
    ]),
  'noto-sans-kr': () => import('@fontsource-variable/noto-sans-kr'),
}

export function loadFont(font) {
  const loader = FONT_LOADERS[font]
  return loader ? loader().catch(() => {}) : Promise.resolve()
}

// 글꼴 선택 화면의 미리보기용: 모든 글꼴 CSS를 불러온다
export function loadAllFonts() {
  return Promise.all(Object.keys(FONT_LOADERS).map(loadFont))
}

export function getFont() {
  return readSetting(FONT_KEY, FONTS, 'default')
}

export function setFont(font) {
  font = FONTS.includes(font) ? font : 'default'
  loadFont(font)
  applySetting(FONT_KEY, 'data-font', font, 'default')
}
