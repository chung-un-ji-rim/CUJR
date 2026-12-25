// 홈의 글 목록과 검색 결과. 뒤로 가기나 주제를 오갈 때 다시 묻지 않도록 조건별로 잠깐 기억해 둔다.
// 새로고침하면 사라진다. 목록에 보이는 내용(글, 댓글 수)을 바꾼 뒤에는 clearPostLists()를 부를 것.
const KEEP_MS = 60_000
const MAX_LISTS = 20

const lists = new Map()
let version = 0

// 요청을 보내기 전에 받아 두었다가 savePostList에 넘긴다
export function postListVersion() {
  return version
}

export function getPostList(key) {
  const saved = lists.get(key)
  if (saved && Date.now() - saved.savedAt < KEEP_MS) return saved
  lists.delete(key)
  return null
}

// 응답을 기다리는 사이 목록이 비워졌다면(글 삭제 등) 옛 내용이므로 기억하지 않는다.
// '더 불러오기'로 늘린 목록은 첫 페이지를 받은 시각을 이어받아, 1분보다 오래 남지 않게 한다.
export function savePostList(key, requestVersion, list, savedAt = Date.now()) {
  if (requestVersion !== version) return
  lists.delete(key)
  lists.set(key, { ...list, savedAt })
  if (lists.size > MAX_LISTS) lists.delete(lists.keys().next().value)
}

export function clearPostLists() {
  lists.clear()
  version += 1
}
