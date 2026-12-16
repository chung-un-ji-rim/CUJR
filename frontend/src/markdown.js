// 게시글 본문(Markdown) 처리 공통 함수
// 본문에는 이미지가 고유 이름으로만 저장된다: ![설명](diagram-1) 또는 <img src="diagram-1" width="320">
// 화면에 보여줄 때만 실제 이미지 주소로 바꾼다.
import { marked } from 'marked'
import DOMPurify from 'dompurify'

// API 주소: VITE_API_URL이 있으면 그 값, 없으면 개발 서버는 Flask(5000), 배포 빌드는 화면과 같은 주소('')
export const API_URL = import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? 'http://localhost:5000' : '')
export const IMAGE_BASE = `${API_URL}/api/post-images/`

const UNIQUE_NAME = '[A-Za-z0-9_-]+'
const escapeRegExp = (value) => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

// 저장된 본문 → 화면용: 고유 이름을 이미지 주소로
export function resolveImageNames(content) {
  return content
    .replace(new RegExp(`(!\\[[^\\]]*\\]\\()(${UNIQUE_NAME})\\)`, 'g'), `$1${IMAGE_BASE}$2)`)
    .replace(new RegExp(`(<img\\b[^>]*\\bsrc=")(${UNIQUE_NAME})"`, 'g'), `$1${IMAGE_BASE}$2"`)
}

// 편집기 출력 → 저장용: 이미지 주소를 고유 이름으로
export function stripImageBase(content) {
  const base = escapeRegExp(IMAGE_BASE)
  return content
    .replace(new RegExp(`(!\\[[^\\]]*\\]\\()${base}(${UNIQUE_NAME})\\)`, 'g'), '$1$2)')
    .replace(new RegExp(`(<img\\b[^>]*\\bsrc=")${base}(${UNIQUE_NAME})"`, 'g'), '$1$2"')
}

export function renderMarkdown(content) {
  if (!content) return ''
  return DOMPurify.sanitize(marked.parse(resolveImageNames(content), { breaks: true, gfm: true }), {
    ADD_TAGS: ['u'],
  })
}

// 목록 미리보기용: 서식 기호, 이미지, HTML 태그를 빼고 글자만 남긴다
const plainTextCache = new Map()
const BLOCK_END = /<\/(p|h[1-6]|li|blockquote|pre|div|tr|td|th)>|<br\s*\/?>/gi

export function toPlainText(content) {
  if (!content) return ''
  if (plainTextCache.has(content)) return plainTextCache.get(content)

  // DOMParser로 만든 문서는 화면에 붙지 않아 스크립트·이미지가 실행되거나 로드되지 않는다
  const html = marked.parse(content, { breaks: true, gfm: true }).replace(BLOCK_END, '$& ')
  const body = new DOMParser().parseFromString(html, 'text/html').body
  body.querySelectorAll('script, style, template').forEach((element) => element.remove())
  const text = (body.textContent || '')
    .replace(/\s+/g, ' ')
    .trim()

  if (plainTextCache.size > 300) plainTextCache.clear()
  plainTextCache.set(content, text)
  return text
}
