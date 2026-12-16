// 게시글 본문(Markdown) 처리 공통 함수
// 본문에는 이미지가 고유 이름으로만 저장된다: ![설명](diagram-1) 또는 <img src="diagram-1" width="320">
// 화면에 보여줄 때만 실제 이미지 주소로 바꾼다.
import { marked } from 'marked'
import DOMPurify from 'dompurify'

export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'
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
