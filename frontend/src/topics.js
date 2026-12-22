// 글 목록(미리보기)에서 보여줄 대분야. 3개 이상이면 앞 2개만 보여주고 나머지는 +N으로 줄인다.
const PREVIEW_TOPIC_LIMIT = 2

export function allTopics(post) {
  return post.topics?.length ? post.topics : [post.topic]
}

export function previewTopics(post) {
  const all = allTopics(post)
  if (all.length <= PREVIEW_TOPIC_LIMIT) return { shown: all, hidden: [] }
  return { shown: all.slice(0, PREVIEW_TOPIC_LIMIT), hidden: all.slice(PREVIEW_TOPIC_LIMIT) }
}
