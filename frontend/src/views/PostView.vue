<script setup>
import { ref, computed, nextTick, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import PostTypeLabel from '../components/PostTypeLabel.vue'
import {
  ArrowLeft,
  MessageCircle,
  UserRound,
  MoreHorizontal,
  CornerDownRight,
  Star,
  AlertTriangle,
  Eye,
  ThumbsUp,
  ThumbsDown,
  Bookmark,
} from 'lucide-vue-next'

import { renderMarkdown } from '../markdown'
import { sensitiveTypeLabel, limits, loadPostSettings } from '../post_settings'
import { API_URL, profileImageSrc } from '../config'
import { fetchMe, clearMe } from '../me'
import { clearPostLists } from '../postListCache'
const router = useRouter()
const route = useRoute()

const post = ref(null)
const comments = ref([])
const appendages = ref([])
const currentUserHash = ref('')
const currentUserName = ref('')
const currentUserImage = ref('')
const currentRating = ref(null)
const recommended = ref(false)
const bookmarked = ref(false)
const bookmarkSaving = ref(false)
const appendageInput = ref('')
const editingAppendageId = ref(null)
const editAppendageContent = ref('')
const hoverRating = ref(0)
const STAR_SIZE = 32
const reported = ref(false)
const errorMessage = ref('')
const loading = ref(true)

const commentInput = ref('')
const replyInput = ref('')
const replyTarget = ref(null)
const responseCommentInputs = ref({})
const responseEditingCommentId = ref(null)
const responseEditContent = ref('')
const currentResponseIndex = ref(0)
const responseTrack = ref(null)
const editingCommentId = ref(null)
const editContent = ref('')

const postId = computed(() => route.params.id)

const renderedPostContent = computed(() => renderMarkdown(post.value?.content))

const topComments = computed(() => comments.value.filter((comment) => comment.parent_id === null))

function repliesOf(commentId) {
  return comments.value.filter((comment) => comment.parent_id === commentId)
}

function formatDate(value) {
  if (!value) return ''

  return new Date(value).toLocaleString('ko-KR', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}

async function loadData() {
  loading.value = true
  errorMessage.value = ''

  try {
    const [me, postResponse, commentResponse, appendageResponse] = await Promise.all([
      fetchMe(),
      fetch(`${API_URL}/api/posts/${postId.value}`, { credentials: 'include' }),
      fetch(`${API_URL}/api/posts/${postId.value}/comments`, { credentials: 'include' }),
      fetch(`${API_URL}/api/posts/${postId.value}/appendages`, { credentials: 'include' }),
    ])

    if (!me || postResponse.status === 401) {
      clearMe()
      router.replace('/')
      return
    }

    if (!postResponse.ok) {
      throw new Error('게시글을 찾을 수 없습니다.')
    }

    const postData = await postResponse.json()
    const commentData = await commentResponse.json()
    const appendageData = await appendageResponse.json()

    currentUserHash.value = me.user_hash
    currentUserName.value = me.name || me.email?.split('@')[0] || '사용자'
    currentUserImage.value = me.profile_image || ''
    post.value = postData.post
    comments.value = commentData.comments
    const loadedAppendages = appendageData.appendages || []
    loadedAppendages.forEach((appendage) => {
      appendage.recognized = Number(appendage.recognized) === 0 ? 0 : 1
      appendage.comments = appendage.comments || []
    })
    appendages.value = loadedAppendages
    currentRating.value = postData.actions?.rating ?? null
    recommended.value = postData.actions?.recommended ?? false
    bookmarked.value = postData.actions?.bookmarked ?? false
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
  }
}

// #은 똑같은 태그만 찾지만 띄어쓰기에서 끊기므로, 띄어쓴 태그는 태그 범위로 찾는다
function tagQuery(tag) {
  return /\s/.test(tag) ? { q: tag, in: 'tag' } : { q: `#${tag}` }
}

function isMyPost() {
  return post.value?.author_hash === currentUserHash.value
}

function isMyComment(comment) {
  return comment.author_hash === currentUserHash.value
}

function startReply(comment) {
  replyTarget.value = comment
  replyInput.value = ''
}

function cancelReply() {
  replyTarget.value = null
  replyInput.value = ''
}

async function submitComment(parentId = null) {
  const content = parentId === null ? commentInput.value : replyInput.value

  if (!content.trim()) return

  try {
    const response = await fetch(`${API_URL}/api/posts/${postId.value}/comments`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        content: content.trim(),
        parent_id: parentId,
      }),
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.error || '댓글 작성에 실패했습니다.')
    }

    clearPostLists()
    commentInput.value = ''
    cancelReply()
    comments.value.push({
      id: data.id,
      post_id: postId.value,
      parent_id: parentId,
      content,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      author_hash: currentUserHash.value,
      author_name: currentUserName.value,
      author_image: currentUserImage.value,
    })
  } catch (error) {
    errorMessage.value = error.message
  }
}

function startEditComment(comment) {
  editingCommentId.value = comment.id
  editContent.value = comment.content
}

async function saveComment(commentId) {
  if (!editContent.value.trim()) return

  try {
    const response = await fetch(`${API_URL}/api/comments/${commentId}`, {
      method: 'PUT',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content: editContent.value.trim() }),
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.error || '댓글 수정에 실패했습니다.')
    }

    editingCommentId.value = null
    const target = comments.value.find((comment) => comment.id === commentId)
    if (target) {
      target.content = editContent.value.trim()
      target.updated_at = new Date().toISOString()
    }
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function removeComment(commentId) {
  if (!confirm('댓글을 삭제할까요? 대댓글도 함께 삭제됩니다.')) return

  try {
    const response = await fetch(`${API_URL}/api/comments/${commentId}`, {
      method: 'DELETE',
      credentials: 'include',
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.error || '댓글 삭제에 실패했습니다.')
    }

    clearPostLists()
    comments.value = comments.value.filter(
      (comment) => comment.id !== commentId && comment.parent_id !== commentId,
    )
  } catch (error) {
    errorMessage.value = error.message
  }
}

function editPost() {
  router.push(`/post/${postId.value}/edit`)
}

async function removePost() {
  if (!confirm('게시글을 삭제할까요? 댓글과 대댓글도 모두 삭제됩니다.')) {
    return
  }

  try {
    const response = await fetch(`${API_URL}/api/posts/${postId.value}`, {
      method: 'DELETE',
      credentials: 'include',
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.error || '게시글 삭제에 실패했습니다.')
    }

    clearPostLists()
    router.replace('/home')
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function reportPost() {
  const reason = prompt('신고 사유를 입력해주세요.', '부적절한 게시글')
  if (reason === null) return

  try {
    const response = await fetch(`${API_URL}/api/posts/${postId.value}/report`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reason: reason.trim() }),
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '신고에 실패했습니다.')
    reported.value = true
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function reportItem(url) {
  const reason = prompt('신고 사유를 입력해주세요.', '부적절한 내용')
  if (reason === null) return
  const response = await fetch(`${API_URL}${url}/report`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason: reason.trim() }),
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || '신고에 실패했습니다.')
}

async function reportComment(commentId) {
  try {
    await reportItem(`/api/comments/${commentId}`)
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function reportAppendage(appendageId) {
  try {
    await reportItem(`/api/appendages/${appendageId}`)
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function ratePost(score) {
  try {
    const response = await fetch(`${API_URL}/api/posts/${postId.value}/rating`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ score }),
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '평가에 실패했습니다.')

    currentRating.value = data.rating
    post.value.rating_count = data.rating_count
    post.value.rating_average = data.rating_average
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    hoverRating.value = 0 // 터치에서는 손을 떼도 미리보기가 남으므로 저장된 점수로 되돌린다
  }
}

// 별 하나가 채워진 정도(0, 0.5, 1). 고르는 중이면 그 점수, 아니면 내가 준 점수를 보여준다
function starFill(star) {
  const score = hoverRating.value || currentRating.value || 0
  return Math.min(Math.max(score - star + 1, 0), 1)
}

async function toggleBookmark() {
  if (bookmarkSaving.value) return
  bookmarkSaving.value = true
  errorMessage.value = ''

  try {
    const response = await fetch(`${API_URL}/api/posts/${postId.value}/bookmark`, {
      method: bookmarked.value ? 'DELETE' : 'PUT',
      credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '저장하지 못했습니다.')
    bookmarked.value = data.bookmarked
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    bookmarkSaving.value = false
  }
}

async function toggleJournalRecognition() {
  try {
    const response = await fetch(`${API_URL}/api/posts/${postId.value}/recognition`, {
      method: 'POST',
      credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '처리하지 못했습니다.')
    recommended.value = data.unrecognized
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function toggleResponseRecognition(appendage) {
  try {
    const response = await fetch(`${API_URL}/api/appendages/${appendage.id}/recognition`, {
      method: 'POST',
      credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '처리하지 못했습니다.')
    appendage.recognized = data.recognized ? 1 : 0
    sortAppendages()
    await nextTick()
    showResponse(appendage.id)
  } catch (error) {
    errorMessage.value = error.message
  }
}

function responseCommentsOf(appendage) {
  return (appendage.comments || []).filter((comment) => comment.parent_id === null)
}

async function submitResponseComment(appendage) {
  const content = responseCommentInputs.value[appendage.id] || ''
  if (!content.trim()) return
  try {
    const response = await fetch(`${API_URL}/api/appendages/${appendage.id}/comments`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content: content.trim(), parent_id: null }),
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '리스폰스 댓글 작성에 실패했습니다.')
    clearPostLists()
    responseCommentInputs.value[appendage.id] = ''
    appendage.comments.push({
      id: data.id,
      post_id: postId.value,
      appendage_id: appendage.id,
      parent_id: null,
      content: content.trim(),
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      author_hash: currentUserHash.value,
      author_name: currentUserName.value,
      author_image: currentUserImage.value,
      recognized: 1,
      comments: [],
    })
  } catch (error) {
    errorMessage.value = error.message
  }
}

function startResponseEdit(comment) {
  responseEditingCommentId.value = comment.id
  responseEditContent.value = comment.content
}

async function saveResponseComment(appendage, comment) {
  if (!responseEditContent.value.trim()) return
  try {
    const response = await fetch(`${API_URL}/api/comments/${comment.id}`, {
      method: 'PUT',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content: responseEditContent.value.trim() }),
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '댓글 수정에 실패했습니다.')
    comment.content = responseEditContent.value.trim()
    comment.updated_at = new Date().toISOString()
    responseEditingCommentId.value = null
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function removeResponseComment(appendage, commentId) {
  if (!confirm('댓글을 삭제할까요?')) return
  try {
    const response = await fetch(`${API_URL}/api/comments/${commentId}`, {
      method: 'DELETE',
      credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '댓글 삭제에 실패했습니다.')
    clearPostLists()
    appendage.comments = appendage.comments.filter(
      (comment) => comment.id !== commentId && comment.parent_id !== commentId,
    )
  } catch (error) {
    errorMessage.value = error.message
  }
}

function handleResponseScroll(event) {
  const width = event.currentTarget.clientWidth
  if (width) currentResponseIndex.value = Math.round(event.currentTarget.scrollLeft / width)
}

// 인정된 리스폰스가 왼쪽에 오게 한다 (서버의 정렬과 같게)
function sortAppendages() {
  appendages.value.sort(
    (left, right) =>
      right.recognized - left.recognized ||
      new Date(left.created_at) - new Date(right.created_at) ||
      left.id - right.id,
  )
}

function showResponse(appendageId) {
  const track = responseTrack.value
  const index = appendages.value.findIndex((appendage) => appendage.id === appendageId)
  if (track && index >= 0) track.scrollTo({ left: index * track.clientWidth })
}

// 리스폰스를 쓸 수 없는 이유. 쓸 수 있으면 빈 문자열
const responseBlockedReason = computed(() => {
  if (isMyPost()) return '본인 글에는 리스폰스를 작성할 수 없습니다.'
  if (appendages.value.some(isMyAppendage)) return '이 글에 이미 리스폰스를 작성했습니다.'
  if (!post.value?.response_open) return '작성된 지 1주가 지난 글에는 리스폰스를 작성할 수 없습니다.'
  return ''
})

async function submitAppendage() {
  if (!appendageInput.value.trim()) return

  try {
    const response = await fetch(`${API_URL}/api/posts/${postId.value}/appendages`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content: appendageInput.value.trim() }),
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '리스폰스 작성에 실패했습니다.')

    const newContent = appendageInput.value.trim()
    appendageInput.value = ''
    appendages.value.push({
      id: data.id,
      post_id: postId.value,
      content: newContent,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      author_hash: currentUserHash.value,
      author_name: currentUserName.value,
      author_image: currentUserImage.value,
      recognized: 1,
      comments: [],
    })
    sortAppendages()
    await nextTick()
    showResponse(data.id)
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function saveAppendage(appendageId) {
  if (!editAppendageContent.value.trim()) return

  try {
    const response = await fetch(`${API_URL}/api/appendages/${appendageId}`, {
      method: 'PUT',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content: editAppendageContent.value.trim() }),
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '리스폰스 수정에 실패했습니다.')
    editingAppendageId.value = null
    const target = appendages.value.find((appendage) => appendage.id === appendageId)
    if (target) {
      target.content = editAppendageContent.value.trim()
      target.updated_at = new Date().toISOString()
    }
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function removeAppendage(appendageId) {
  if (!confirm('리스폰스를 삭제할까요?')) return

  try {
    const response = await fetch(`${API_URL}/api/appendages/${appendageId}`, {
      method: 'DELETE',
      credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '리스폰스 삭제에 실패했습니다.')
    clearPostLists() // 딸린 댓글도 지워져 댓글 수가 달라진다
    appendages.value = appendages.value.filter((appendage) => appendage.id !== appendageId)
  } catch (error) {
    errorMessage.value = error.message
  }
}

function isMyAppendage(appendage) {
  return appendage.author_hash === currentUserHash.value
}

function startEditAppendage(appendage) {
  editingAppendageId.value = appendage.id
  editAppendageContent.value = appendage.content
}

function openAuthorProfile(authorHash, authorEmail) {
  if (!authorHash) return
  if (authorHash === currentUserHash.value) {
    router.push('/my')
  } else {
    const slug = authorEmail?.split('@')[0]
    if (slug) router.push(`/profile/${encodeURIComponent(slug)}`)
  }
}

onMounted(() => {
  // 민감 유형 이름(정치 등)용. 못 받아도 값(politics 등)으로 표시되니 오류는 무시
  loadPostSettings().catch(() => {})
  loadData()
})
</script>

<template>
  <main class="post-page">
    <header class="topbar">
      <button class="back-button" @click="router.push('/home')">
        <ArrowLeft :size="20" />
      </button>
      <span>게시글</span>
    </header>

    <div v-if="loading" class="state">불러오는 중...</div>

    <div v-else-if="!post" class="state">
      {{ errorMessage || '게시글이 없습니다.' }}
    </div>

    <template v-else>
      <article class="post-content">
        <div class="post-categories">
          <span
            v-for="(topic, index) in post.topics?.length ? post.topics : [post.topic]"
            :key="topic"
            :class="['post-category', { primary: index === 0 }]"
          >
            {{ topic }}
          </span>
        </div>
        <div v-if="post.sensitive_types?.length" class="sensitive-warning">
          민감 콘텐츠 · {{ post.sensitive_types.map(sensitiveTypeLabel).join(', ') }}
        </div>

        <h1><PostTypeLabel :type="post.post_type" />{{ post.title }}</h1>

        <div class="author-row">
          <button
            type="button"
            class="profile-link"
            @click="openAuthorProfile(post.author_hash, post.author_email)"
          >
            <img v-if="post.author_image" :src="profileImageSrc(post.author_image)" alt="" />
            <div v-else class="avatar-placeholder">
              <UserRound :size="18" />
            </div>

            <div class="author-info">
              <strong>{{
                post.author_name || post.author_email?.split('@')[0] || '사용자'
              }}</strong>
              <span>{{ formatDate(post.created_at) }}</span>
            </div>
          </button>
        </div>

        <div :class="['post-body', { blurred: post.report_blocked }]">
          <template v-if="post.report_blocked">신고 처리로 내용이 차단되었습니다.</template>
          <div v-else class="rendered-markdown" v-html="renderedPostContent"></div>
        </div>

        <div v-if="post.source_info" :class="['source-section', { blurred: post.report_blocked }]">
          <strong>출처</strong>
          <p>{{ post.source_info }}</p>
        </div>

        <div v-if="post.tags?.length" class="post-tags">
          <RouterLink v-for="tag in post.tags" :key="tag" :to="{ path: '/home', query: tagQuery(tag) }"
            >#{{ tag }}</RouterLink
          >
        </div>

        <div class="engagement-panel">
          <div class="engagement-row">
            <button
              type="button"
              :class="['bookmark-button', { active: bookmarked }]"
              :disabled="bookmarkSaving"
              :aria-pressed="bookmarked"
              @click="toggleBookmark"
            >
              <Bookmark :size="17" :fill="bookmarked ? 'var(--color-star)' : 'none'" />
              {{ bookmarked ? '저장됨' : '저장' }}
            </button>

            <button
              :class="['recommend-button', { active: recommended }]"
              :disabled="!post.recognition_open"
              :title="post.recognition_open ? undefined : '작성된 지 1주가 지나 집계가 끝났습니다.'"
              @click="toggleJournalRecognition"
            >
              <ThumbsDown :size="17" :fill="recommended ? 'var(--color-star)' : 'none'" />
              {{ !post.recognition_open ? '미인정 집계 종료' : recommended ? '일지로 미인정 취소' : '일지로 미인정' }}
            </button>

            <button
              :class="['report-button', { reported }]"
              :disabled="reported"
              @click="reportPost"
              aria-label="게시글 신고"
            >
              <AlertTriangle :size="16" />
              {{ reported ? '신고됨' : '신고' }}
            </button>
          </div>

          <div class="rating-panel">
            <strong
              >별점 {{ post.rating_count || 0 }}개 · 평균
              {{ Number(post.rating_average || 0).toFixed(1) }}점</strong
            >

            <div class="rating-row">
              <!-- 별점은 0.5점 단위: 별의 왼쪽 반은 0.5점, 오른쪽 반은 1점 -->
              <div
                class="rating-stars"
                role="group"
                aria-label="별점 주기"
                @mouseleave="hoverRating = 0"
              >
                <span v-for="star in 5" :key="star" class="rating-star">
                  <Star :size="STAR_SIZE" aria-hidden="true" />
                  <span class="star-fill" :style="{ width: `${starFill(star) * STAR_SIZE}px` }">
                    <Star :size="STAR_SIZE" fill="currentColor" aria-hidden="true" />
                  </span>
                  <button
                    v-for="score in [star - 0.5, star]"
                    :key="score"
                    type="button"
                    :aria-label="`${score}점`"
                    :aria-pressed="currentRating === score"
                    @mouseenter="hoverRating = score"
                    @click="ratePost(score)"
                  ></button>
                </span>
              </div>
              <span class="my-rating" aria-live="polite">{{
                currentRating !== null ? `내 별점 ${currentRating.toFixed(1)}점` : ''
              }}</span>
            </div>
          </div>
        </div>

        <div class="post-view-stats">
          <span><Eye :size="15" /> 조회수 {{ post.read_count || 0 }}</span>
          <span v-if="isMyPost()"
            ><ThumbsDown :size="15" /> 미인정 {{ post.unrecognized_count || 0 }}명</span
          >
        </div>

        <div class="post-actions" v-if="isMyPost()">
          <button @click="editPost">수정</button>
          <button class="delete" @click="removePost">삭제</button>
        </div>

        <div v-if="post.updated_at !== post.created_at" class="updated-info">
          수정됨: {{ formatDate(post.updated_at) }}
        </div>
      </article>

      <section class="comments-section">
        <h2>
          <MessageCircle :size="19" />
          댓글 {{ comments.length }}개
        </h2>

        <div class="comment-write">
          <textarea
            v-model="commentInput"
            placeholder="댓글을 입력해주세요."
            rows="3"
            :maxlength="limits.comment ?? 5000"
          ></textarea>

          <button @click="submitComment()">댓글 작성</button>
        </div>

        <div v-if="topComments.length === 0" class="no-comments">아직 댓글이 없습니다.</div>

        <div v-for="comment in topComments" :key="comment.id" class="comment">
          <div class="comment-author">
            <button
              type="button"
              class="comment-profile-link"
              @click="openAuthorProfile(comment.author_hash, comment.author_email)"
            >
              <img v-if="comment.author_image" :src="profileImageSrc(comment.author_image)" alt="" />
              <div v-else class="mini-placeholder"><UserRound :size="14" /></div>
              <strong>{{
                comment.author_name || comment.author_email?.split('@')[0] || '사용자'
              }}</strong>
            </button>
            <span>{{ formatDate(comment.created_at) }}</span>
          </div>

          <div v-if="editingCommentId === comment.id">
            <textarea v-model="editContent" rows="3"></textarea>
            <div class="small-actions">
              <button @click="saveComment(comment.id)">저장</button>
              <button @click="editingCommentId = null">취소</button>
            </div>
          </div>

          <p v-else class="comment-content">{{ comment.content }}</p>

          <div class="comment-actions">
            <button @click="startReply(comment)">답글</button>
            <button @click="reportComment(comment.id)">신고</button>

            <template v-if="isMyComment(comment)">
              <button @click="startEditComment(comment)">수정</button>
              <button class="delete" @click="removeComment(comment.id)">삭제</button>
            </template>
          </div>

          <div v-if="replyTarget?.id === comment.id" class="reply-write">
            <textarea
              v-model="replyInput"
              placeholder="답글을 입력해주세요."
              rows="2"
              :maxlength="limits.comment ?? 5000"
            ></textarea>

            <div class="small-actions">
              <button @click="submitComment(comment.id)">답글 작성</button>
              <button @click="cancelReply">취소</button>
            </div>
          </div>

          <div v-for="reply in repliesOf(comment.id)" :key="reply.id" class="reply">
            <CornerDownRight :size="17" class="reply-icon" />

            <div class="reply-inner">
              <div class="comment-author">
                <button
                  type="button"
                  class="comment-profile-link"
                  @click="openAuthorProfile(reply.author_hash, reply.author_email)"
                >
                  <img v-if="reply.author_image" :src="profileImageSrc(reply.author_image)" alt="" />
                  <div v-else class="mini-placeholder"><UserRound :size="14" /></div>
                  <strong>{{
                    reply.author_name || reply.author_email?.split('@')[0] || '사용자'
                  }}</strong>
                </button>
                <span>{{ formatDate(reply.created_at) }}</span>
              </div>

              <div v-if="editingCommentId === reply.id">
                <textarea v-model="editContent" rows="2"></textarea>
                <div class="small-actions">
                  <button @click="saveComment(reply.id)">저장</button>
                  <button @click="editingCommentId = null">취소</button>
                </div>
              </div>

              <p v-else class="comment-content">{{ reply.content }}</p>

              <div class="comment-actions">
                <button @click="reportComment(reply.id)">신고</button>
                <template v-if="isMyComment(reply)">
                  <button @click="startEditComment(reply)">수정</button>
                  <button class="delete" @click="removeComment(reply.id)">삭제</button>
                </template>
              </div>
            </div>
          </div>
        </div>

        <p v-if="errorMessage" class="error-message">
          {{ errorMessage }}
        </p>
      </section>

      <section class="comments-section appendages-section">
        <h2>
          <MessageCircle :size="19" />
          리스폰스 {{ appendages.length }}개
        </h2>

        <p v-if="responseBlockedReason" class="response-blocked">{{ responseBlockedReason }}</p>
        <div v-else class="comment-write">
          <textarea
            v-model="appendageInput"
            placeholder="리스폰스를 입력해주세요."
            rows="3"
            :maxlength="limits.response ?? 5000"
          ></textarea>

          <button @click="submitAppendage">리스폰스 작성</button>
        </div>

        <div v-if="appendages.length === 0" class="no-comments">아직 리스폰스가 없습니다.</div>

        <div ref="responseTrack" class="response-track" @scroll.passive="handleResponseScroll">
          <div v-for="appendage in appendages" :key="appendage.id" class="response-slide">
            <div :class="['comment', { 'unrecognized-response': appendage.recognized === 0 }]">
              <div class="comment-author">
                <button
                  type="button"
                  class="comment-profile-link"
                  @click="openAuthorProfile(appendage.author_hash, appendage.author_email)"
                >
                  <img v-if="appendage.author_image" :src="profileImageSrc(appendage.author_image)" alt="" />
                  <div v-else class="mini-placeholder"><UserRound :size="14" /></div>
                  <strong>{{
                    appendage.author_name || appendage.author_email?.split('@')[0] || '사용자'
                  }}</strong>
                </button>
                <span>{{ formatDate(appendage.created_at) }}</span>
              </div>

              <div v-if="editingAppendageId === appendage.id">
                <textarea v-model="editAppendageContent" rows="3"></textarea>
                <div class="small-actions">
                  <button @click="saveAppendage(appendage.id)">저장</button>
                  <button @click="editingAppendageId = null">취소</button>
                </div>
              </div>

              <p v-else class="comment-content">{{ appendage.content }}</p>

              <div class="comment-actions">
                <button @click="reportAppendage(appendage.id)">신고</button>
                <button v-if="isMyPost()" @click="toggleResponseRecognition(appendage)">
                  {{ appendage.recognized === 0 ? '리스폰스로 인정' : '리스폰스로 미인정' }}
                </button>
              </div>
              <div class="response-comments">
                <div class="response-comment-write">
                  <textarea
                    v-model="responseCommentInputs[appendage.id]"
                    placeholder="리스폰스에 댓글 달기"
                    rows="3"
                    :maxlength="limits.comment ?? 5000"
                  ></textarea>
                  <button @click="submitResponseComment(appendage)">댓글</button>
                </div>
                <div
                  v-for="comment in responseCommentsOf(appendage)"
                  :key="comment.id"
                  class="response-comment"
                >
                  <div class="comment-author">
                    <button
                      type="button"
                      class="comment-profile-link"
                      @click="openAuthorProfile(comment.author_hash, comment.author_email)"
                    >
                      <img v-if="comment.author_image" :src="profileImageSrc(comment.author_image)" alt="" />
                      <div v-else class="mini-placeholder"><UserRound :size="14" /></div>
                      <strong>{{
                        comment.author_name || comment.author_email?.split('@')[0] || '사용자'
                      }}</strong>
                    </button>
                    <span>{{ formatDate(comment.created_at) }}</span>
                  </div>
                  <template v-if="responseEditingCommentId === comment.id">
                    <textarea v-model="responseEditContent" rows="3"></textarea>
                    <div class="small-actions">
                      <button @click="saveResponseComment(appendage, comment)">저장</button>
                      <button @click="responseEditingCommentId = null">취소</button>
                    </div>
                  </template>
                  <p v-else class="comment-content">{{ comment.content }}</p>
                  <div class="comment-actions">
                    <button @click="reportComment(comment.id)">신고</button>
                    <template v-if="isMyComment(comment)">
                      <button @click="startResponseEdit(comment)">수정</button>
                      <button class="delete" @click="removeResponseComment(appendage, comment.id)">
                        삭제
                      </button>
                    </template>
                  </div>
                </div>
              </div>
              <div v-if="isMyAppendage(appendage)" class="comment-actions">
                <button @click="startEditAppendage(appendage)">수정</button>
                <button class="delete" @click="removeAppendage(appendage.id)">삭제</button>
              </div>
            </div>
          </div>
        </div>
        <div v-if="appendages.length > 1" class="response-dots" aria-label="리스폰스 위치">
          <span
            v-for="(_, index) in appendages"
            :key="index"
            :class="{ active: currentResponseIndex === index }"
          ></span>
        </div>
      </section>
    </template>
  </main>
</template>

<style scoped>
* {
  box-sizing: border-box;
}

.post-page {
  min-height: 100vh;
  background: transparent;
  color: var(--color-text);
  padding-bottom: 60px;
  display: flex;
  flex-direction: column;
}
.post-page > .appendages-section {
  order: 2;
}
.post-page > .comments-section:not(.appendages-section) {
  order: 3;
}

.topbar {
  height: 62px;
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 0 20px;
  background: var(--color-surface);
  border-bottom: var(--border-width) var(--border-style) var(--color-border);
  font-size: 15px;
  font-weight: 700;
  border-image: var(--topbar-frame);
}

.back-button {
  width: 36px;
  height: 36px;
  border: 0;
  border-radius: calc(9px * var(--radius-scale));
  background: var(--color-surface-muted);
  display: grid;
  place-items: center;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.post-content,
.comments-section,
.appendages-section {
  max-width: 760px;
  margin: 20px auto 0;
  padding: 25px;
  background: var(--color-surface);
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(15px * var(--radius-scale));
  box-shadow: var(--shadow-surface);
  border-image: var(--frame);
  background-image: var(--surface-image);
}

.post-category {
  display: inline-block;
  padding: 6px 10px;
  border-radius: calc(7px * var(--radius-scale));
  background: var(--color-primary-soft);
  color: var(--color-link);
  font-size: 12px;
  border: 0 solid;
  border-image: var(--badge-frame);
}
.post-categories {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.post-category.primary {
  background: var(--color-primary-soft);
  font-weight: 700;
}
.post-category b {
  margin-left: 4px;
  font-size: 9px;
  color: var(--color-link);
}

.sensitive-warning {
  display: inline-block;
  margin: 10px 0 0 8px;
  padding: 6px 10px;
  border-radius: calc(7px * var(--radius-scale));
  background: var(--color-warning-soft);
  color: var(--color-warning);
  border: var(--border-width) var(--border-style) var(--color-warning-soft-border);
  font-size: 12px;
  font-weight: 700;
}

.post-content h1 {
  font-size: 25px;
  line-height: 1.4;
  margin: 17px 0;
  overflow-wrap: anywhere;
}

.author-row,
.comment-author,
.appendage-author {
  display: flex;
  align-items: center;
  gap: 9px;
}

.author-row img,
.avatar-placeholder {
  width: 38px;
  height: 38px;
  border-radius: var(--radius-avatar);
  object-fit: cover;
  border: 0 solid;
  border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(38px * var(--avatar-outset)) stretch;
  box-shadow: 0 0 0 calc(38px * var(--avatar-outset)) transparent;
}

.avatar-placeholder,
.mini-placeholder {
  display: grid;
  place-items: center;
  background: var(--color-divider);
  color: var(--color-text-muted);
}

.author-info {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.author-info strong {
  font-size: 13px;
}

.author-info span {
  color: var(--color-text-subtle);
  font-size: 11px;
}

.post-body {
  min-height: 150px;
  margin-top: 30px;
  padding: 25px 0;
  border-top: var(--border-width) var(--border-style) var(--color-divider);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  line-height: 1.8;
  font-size: 14px;
  border-image: var(--divider-top);
}

.post-body.blurred {
  filter: blur(4px);
}

.source-section {
  margin-top: 15px;
  padding: 10px;
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-success-soft);
  color: var(--color-success);
}

.post-tags {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.post-tags a {
  text-decoration: none;
  padding: 6px 10px;
  border-radius: calc(12px * var(--radius-scale));
  background: var(--color-tag-soft);
  color: var(--color-tag);
  font-size: 12px;
}

.engagement-panel {
  margin-top: 15px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.engagement-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.engagement-row button {
  white-space: nowrap;
}

.recommend-button,
.report-button {
  height: 38px;
  border: 0;
  border-radius: calc(10px * var(--radius-scale));
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  cursor: pointer;
}

.recommend-button {
  padding: 0 12px;
  background: var(--color-accent-soft);
  color: var(--color-accent);
}

.recommend-button.active {
  background: var(--color-accent);
  color: var(--color-on-accent);
}

.recommend-button:disabled {
  opacity: 0.55;
  cursor: default;
}

.recommend-button span {
  min-width: 20px;
  border-radius: calc(999px * var(--radius-scale));
  background: rgba(255, 255, 255, 0.18);
  padding: 2px 6px;
  font-size: 12px;
}

.report-button {
  width: 76px;
  padding: 0 8px;
  background: var(--color-danger-soft);
  color: var(--color-danger);
  font-size: 12px;
}

.report-button:hover {
  background: var(--color-danger-soft);
}

.report-button.reported {
  background: var(--color-surface-muted);
  color: var(--color-text-muted);
  cursor: default;
}

.rating-panel {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.rating-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 10px;
}

.rating-stars {
  display: flex;
  margin-left: -3px; /* 별 둘레 여백만큼 당겨 글자와 왼쪽을 맞춘다 */
  color: var(--color-text-subtle);
}

.rating-star {
  position: relative;
  display: flex;
  padding: 3px;
}

.rating-star svg {
  flex: none;
}

/* 채운 별을 빈 별 위에 겹치고 점수만큼만 보여준다 */
.star-fill {
  position: absolute;
  inset: 3px auto 3px 3px;
  overflow: hidden;
  color: var(--color-star);
}

/* 별 위에 겹친 투명한 버튼 두 개 */
.engagement-panel .rating-stars button {
  position: absolute;
  inset: 0 50% 0 0;
  padding: 0;
  background: none;
  box-shadow: none;
  border-radius: 0;
  border-image-source: none;
}

.engagement-panel .rating-stars button:last-child {
  inset: 0 0 0 50%;
}

.my-rating {
  color: var(--color-text-muted);
  font-size: 13px;
}

.engagement-panel button {
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  padding: 10px;
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: 14px;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--button-frame);
}

.engagement-panel .bookmark-button {
  height: 38px;
  display: inline-flex;
  align-items: center;
  gap: 7px;
}

.engagement-panel .active {
  background: var(--color-primary-hover);
  border-image-source: none;
}

.post-view-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 12px;
  color: var(--color-text-subtle);
  font-size: 12px;
}

.post-view-stats span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.post-actions,
.small-actions,
.comment-actions {
  display: flex;
  gap: 8px;
}

.post-actions {
  justify-content: flex-end;
}

.post-actions button,
.comment-actions button,
.small-actions button {
  border: 0;
  border-radius: calc(7px * var(--radius-scale));
  padding: 7px 10px;
  background: var(--color-surface-muted);
  color: var(--color-text-secondary);
  font-size: 12px;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

button.delete {
  color: var(--color-danger);
}

.updated-info {
  margin-top: 12px;
  color: var(--color-text-subtle);
  font-size: 11px;
  text-align: right;
}

.comments-section h2 {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 17px;
  margin: 0 0 20px;
}

.comment-write {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 9px;
  padding-bottom: 22px;
  border-bottom: var(--border-width) var(--border-style) var(--color-divider);
  border-image: var(--divider-bottom);
}

textarea {
  width: 100%;
  resize: vertical;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: calc(9px * var(--radius-scale));
  padding: 11px;
  font: inherit;
  font-size: 13px;
  outline: none;
  line-height: 1.6;
}

textarea:focus {
  border-color: var(--color-primary);
}

.comment-write button,
.reply-write button {
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  padding: 9px 14px;
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: 12px;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--button-frame);
}

.response-blocked {
  color: var(--color-text-muted);
  font-size: 13px;
}

.no-comments {
  text-align: center;
  padding: 30px 0;
  color: var(--color-text-subtle);
  font-size: 13px;
}

.comment {
  padding: 20px 0;
  border-bottom: var(--border-width) var(--border-style) var(--color-divider);
  border-image: var(--divider-bottom);
}

.comment-author img,
.mini-placeholder {
  width: 27px;
  height: 27px;
  border-radius: var(--radius-avatar);
  object-fit: cover;
  border: 0 solid;
  border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(27px * var(--avatar-outset)) stretch;
  box-shadow: 0 0 0 calc(27px * var(--avatar-outset)) transparent;
  margin: 0 calc(27px * var(--avatar-outset) * var(--avatar-room)); /* 액자가 스크롤 상자에 잘리지 않게 */
}

.comment-author strong {
  font-size: 12px;
}

.comment-author span {
  color: var(--color-text-subtle);
  font-size: 10px;
  margin-left: auto;
}

.comment-content {
  margin: 12px 0;
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.unrecognized-response {
  opacity: 0.45;
}

.comment-actions {
  margin-top: 10px;
}

.reply-write {
  margin: 13px 0 13px 20px;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
}

.reply {
  display: flex;
  gap: 9px;
  margin: 17px 0 0 15px;
}

.reply-icon {
  color: var(--color-text-subtle);
  flex-shrink: 0;
}

.reply-inner {
  flex: 1;
  min-width: 0;
}

.small-actions {
  margin-top: 7px;
}

.state {
  text-align: center;
  padding: 80px 20px;
  color: var(--color-text-muted);
}

.error-message {
  color: var(--color-danger);
  font-size: 13px;
}

.appendages-section {
  margin-top: 30px;
}

.response-track {
  display: flex;
  width: 100%;
  overflow-x: auto;
  scroll-snap-type: x mandatory;
  scrollbar-width: none;
}

.response-track::-webkit-scrollbar {
  display: none;
}

.response-slide {
  flex: 0 0 100%;
  min-width: 0;
  scroll-snap-align: start;
}

.response-slide > .comment {
  min-height: 220px;
  box-sizing: border-box;
}

.response-dots {
  display: flex;
  justify-content: center;
  gap: 6px;
  margin-top: 12px;
}

.response-dots span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-text-subtle);
}

.response-dots span.active {
  width: 18px;
  border-radius: calc(999px * var(--radius-scale));
  background: var(--color-primary);
}

.response-comments {
  margin-top: 14px;
  padding-top: 12px;
  border-top: var(--border-width) var(--border-style) var(--color-divider);
  border-image: var(--divider-top);
}

.response-comment-write {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
}

.response-comment-write input,
.response-comment-write textarea {
  min-width: 0;
  flex: 1;
  width: 100%;
  height: auto;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: calc(8px * var(--radius-scale));
  padding: 9px;
  font: inherit;
  font-size: 12px;
  font: inherit;
  resize: vertical;
}

.response-comment-write button,
.response-comment > button {
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  padding: 9px 14px;
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: 12px;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--button-frame);
}

.response-comment {
  padding: 20px 0;
  border-bottom: var(--border-width) var(--border-style) var(--color-divider);
  border-image: var(--divider-bottom);
}

.appendage {
  padding: 18px 0;
  border-bottom: var(--border-width) var(--border-style) var(--color-divider);
  border-image: var(--divider-bottom);
}

.appendage-author img,
.mini-placeholder {
  width: 27px;
  height: 27px;
  border-radius: var(--radius-avatar);
  object-fit: cover;
  border: 0 solid;
  border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(27px * var(--avatar-outset)) stretch;
  box-shadow: 0 0 0 calc(27px * var(--avatar-outset)) transparent;
  margin: 0 calc(27px * var(--avatar-outset) * var(--avatar-room)); /* 액자가 스크롤 상자에 잘리지 않게 */
}

.appendage-author strong {
  font-size: 12px;
}

.appendage-author span {
  color: var(--color-text-subtle);
  font-size: 10px;
  margin-left: auto;
}

.appendage-content {
  margin: 10px 0;
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.appendage-actions {
  margin-top: 8px;
  display: flex;
  gap: 8px;
}

.post-body {
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
}

.post-body :deep(.rendered-markdown) {
  width: 100%;
  max-width: 100%;
  min-width: 0;
  box-sizing: border-box;
}

.post-body :deep(.rendered-markdown p) {
  width: 100%;
  max-width: 100%;
  min-width: 0;
  box-sizing: border-box;
  overflow-wrap: anywhere;
}

.post-body :deep(.rendered-markdown img) {
  display: block;
  width: auto;
  max-width: 100%;
  height: auto !important;
  box-sizing: border-box;
  margin: 12px 0;
}
.rendered-markdown {
  width: 100%;
  min-width: 0;
  overflow: visible;
}

.rendered-markdown p {
  width: 100%;
  max-width: 100%;
  overflow: visible;
}

/* 크기를 정하지 않은 이미지는 본문 너비에 맞추고, 크기를 정한 이미지는 그 너비(최대 본문 너비)로 */
.post-body :deep(.rendered-markdown img:not([width])),
.rendered-markdown img:not([width]) {
  width: 100%;
}

.rendered-markdown img {
  display: block;
  width: auto;
  max-width: 100%;
  height: auto;
  object-fit: contain;
  box-sizing: border-box;
  margin: 12px 0;
  border-radius: calc(10px * var(--radius-scale));
}

.rendered-markdown a {
  color: var(--color-link);
}

.profile-link,
.comment-profile-link {
  border: 0;
  background: transparent;
  color: inherit;
  padding: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  text-align: left;
}

.profile-link:hover strong,
.comment-profile-link:hover strong {
  color: var(--color-link);
}

.profile-link:focus-visible,
.comment-profile-link:focus-visible {
  outline: 2px solid var(--color-primary-soft-border);
  outline-offset: 3px;
  border-radius: calc(8px * var(--radius-scale));
}

@media (max-width: 480px) {
  .post-content,
  .comments-section,
  .appendages-section {
    margin: 12px 10px 0;
    padding: 18px;
  }

  .post-content h1 {
    font-size: 21px;
  }

  .comment-author span {
    font-size: 9px;
  }

  .rendered-markdown img:not([width]) {
    width: 100%;
    max-width: 100%;
  }
}
</style>
