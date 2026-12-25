// 화면 설정: 밝기 테마, 스킨, 글꼴. 모두 이 기기(브라우저)에만 저장된다.
// index.html의 인라인 스크립트도 같은 키로 첫 화면 깜빡임을 막으니, 키나 값을 바꾸면 둘 다 바꿀 것.
//  - 테마 색: assets/theme.css
//  - 스킨(꾸미기 테마): skins/ (추가 방법은 skins/README.md)
//  - 글꼴: assets/fonts.css

import { SKINS } from './skins'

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

export function getTheme() {
  return readSetting(THEME_KEY, THEMES, 'system')
}

export function setTheme(theme) {
  applySetting(THEME_KEY, 'data-theme', THEMES.includes(theme) ? theme : 'system', 'system')
}

const SKIN_IDS = SKINS.map((skin) => skin.id)

export function getSkin() {
  return readSetting(SKIN_KEY, SKIN_IDS, 'default')
}

export function setSkin(skin) {
  applySetting(SKIN_KEY, 'data-skin', SKIN_IDS.includes(skin) ? skin : 'default', 'default')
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
