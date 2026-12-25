// 로그인한 회원 정보(/api/me). 화면을 옮길 때마다 다시 묻지 않도록 잠깐 기억해 둔다.
// 권한 확인은 항상 서버가 다시 하므로, 여기 값이 잠시 늦어도 보안에는 영향이 없다.
import { API_URL } from './config'
import { clearPostLists } from './postListCache'

const KEEP_MS = 60_000

let cached = null
let cachedAt = 0

// 로그인하지 않았으면 null, 그 밖의 실패는 오류를 던진다
export async function fetchMe() {
  if (cached && Date.now() - cachedAt < KEEP_MS) return cached

  const response = await fetch(`${API_URL}/api/me`, { credentials: 'include' })
  if (response.status === 401) {
    clearMe()
    return null
  }
  if (!response.ok) throw new Error('회원 정보를 불러오지 못했습니다.')
  cached = await response.json()
  cachedAt = Date.now()
  return cached
}

// 로그아웃하거나 프로필을 바꿨을 때, 세션이 끝난 것을 알았을 때 부른다
export function clearMe() {
  cached = null
  clearPostLists() // 숨긴 민감 유형이나 회원이 바뀌면 볼 수 있는 글도 달라진다
}
