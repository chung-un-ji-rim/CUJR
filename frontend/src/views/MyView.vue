<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import PostTypeLabel from '../components/PostTypeLabel.vue'
import { previewTopics } from '../topics'
import { toPlainText } from '../markdown'
import {
  ArrowLeft,
  MessageCircle,
  UserRound,
  Pencil,
  Trash2,
  Eye,
  ThumbsDown,
  ChevronLeft,
  ChevronRight,
  X,
  Bookmark,
  BookmarkX,
} from 'lucide-vue-next'
import { API_URL, profileImageSrc } from '../config'
import { clearPostLists } from '../postListCache'

const router = useRouter()
const route = useRoute()

// 'mine' = 내가 쓴 글, 'responses' = 내가 리스폰스를 단 글, 'saved' = 저장한 글.
// 글을 보고 뒤로 와도 유지되도록 주소(?tab=saved)에 남긴다
const TAB_PATHS = { mine: '/api/my/posts', responses: '/api/my/responses', saved: '/api/my/bookmarks' }
const activeTab = ref(['responses', 'saved'].includes(route.query.tab) ? route.query.tab : 'mine')
let latestRequest = 0

const posts = ref([])
const postsForList = computed(() =>
  posts.value.map((post) => ({ post, preview: previewTopics(post) })),
)
const topics = ref([])
const selectedTopic = ref('')
const loading = ref(true)
const errorMessage = ref('')
const deleteTarget = ref(null)
const activityDays = ref([])
const selectedWeekIndex = ref(0)
const selectedDate = ref('')
const hasMore = ref(false)
const loadingMore = ref(false)

function weekStart(dateValue) {
  const date = new Date(`${dateValue}T00:00:00Z`)
  const day = date.getUTCDay() || 7
  date.setUTCDate(date.getUTCDate() - day + 1)
  return date.toISOString().slice(0, 10)
}

const activityWeeks = computed(() => {
  const groups = new Map()
  activityDays.value.forEach((day) => {
    const start = weekStart(day.date)
    if (!groups.has(start)) groups.set(start, [])
    groups.get(start).push(day)
  })
  return [...groups.entries()]
    .sort(([left], [right]) => left.localeCompare(right))
    .map(([start, days]) => {
      const anchor = new Date(`${days[0].date}T00:00:00Z`)
      return {
        start,
        label: `${anchor.getUTCMonth() + 1}월 ${Math.ceil(anchor.getUTCDate() / 7)}주차`,
        status: days[0].week_status,
        days,
      }
    })
})

const selectedWeek = computed(() => activityWeeks.value[selectedWeekIndex.value] || null)

const selectedWeekDays = computed(() => {
  if (!selectedWeek.value) return []
  const lookup = new Map(selectedWeek.value.days.map((day) => [day.date, day]))
  const start = new Date(`${selectedWeek.value.start}T00:00:00Z`)
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(start)
    date.setUTCDate(start.getUTCDate() + index)
    const dateValue = date.toISOString().slice(0, 10)
    return lookup.get(dateValue) || {
      date: dateValue,
      journals: 0,
      responses: 0,
      topics: [],
      week_status: selectedWeek.value.status,
    }
  })
})

function moveWeek(direction) {
  selectedWeekIndex.value = Math.max(
    0,
    Math.min(activityWeeks.value.length - 1, selectedWeekIndex.value + direction),
  )
}

function formatCalendarDay(value) {
  const date = new Date(`${value}T00:00:00Z`)
  return `${date.getUTCMonth() + 1}/${date.getUTCDate()}`
}

async function fetchPosts(append = false) {
  const requestId = ++latestRequest
  if (append) loadingMore.value = true
  else loading.value = true
  errorMessage.value = ''

  try {
    const params = new URLSearchParams()
    if (selectedTopic.value) params.set('topic', selectedTopic.value)
    if (selectedDate.value && activeTab.value === 'mine') params.set('at', selectedDate.value)
    if (append) params.set('offset', posts.value.length)
    const query = params.toString() ? `?${params.toString()}` : ''
    const path = TAB_PATHS[activeTab.value]
    const response = await fetch(`${API_URL}${path}${query}`, { credentials: 'include' })

    if (response.status === 401) {
      router.replace('/')
      return
    }

    const data = await response.json()
    // 그 사이 탭이나 주제를 바꿨으면 늦게 온 응답은 버린다
    if (requestId !== latestRequest) return
    if (!response.ok) throw new Error(data.error || '게시글을 불러오지 못했습니다.')

    posts.value = append ? [...posts.value, ...data.posts] : data.posts
    topics.value = data.topics
    hasMore.value = data.has_more === true
  } catch (error) {
    if (requestId === latestRequest) errorMessage.value = error.message
  } finally {
    if (requestId === latestRequest) {
      loading.value = false
      loadingMore.value = false
    }
  }
}

async function fetchActivity() {
  try {
    const meResponse = await fetch(`${API_URL}/api/me`, { credentials: 'include' })
    if (!meResponse.ok) return
    const me = await meResponse.json()
    const response = await fetch(`${API_URL}/api/profiles/${me.user_hash}/activity`, {
      credentials: 'include',
    })
    if (response.ok) {
      activityDays.value = (await response.json()).days || []
      selectedWeekIndex.value = Math.max(activityWeeks.value.length - 1, 0)
    }
  } catch {
    activityDays.value = []
  }
}

function selectTab(tab) {
  if (activeTab.value === tab) return
  activeTab.value = tab
  selectedTopic.value = ''
  router.replace({ query: tab === 'mine' ? {} : { tab } })
  fetchPosts()
}

async function removeBookmark(postId) {
  try {
    const response = await fetch(`${API_URL}/api/posts/${postId}/bookmark`, {
      method: 'DELETE',
      credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '저장을 취소하지 못했습니다.')
    posts.value = posts.value.filter((post) => post.id !== postId)
    // 화면의 글을 다 지웠는데 뒤에 더 있으면 이어서 불러온다
    if (posts.value.length === 0 && hasMore.value) fetchPosts()
  } catch (error) {
    errorMessage.value = error.message
  }
}

function selectTopic(topic) {
  selectedTopic.value = topic
  fetchPosts()
}

function selectCalendarDate(date) {
  selectedDate.value = selectedDate.value === date ? '' : date
  fetchPosts()
}

function openPost(postId) {
  router.push(`/post/${postId}`)
}

function editPost(postId) {
  router.push(`/post/${postId}/edit`)
}

function openDeletePopup(post) {
  deleteTarget.value = post
}

function closeDeletePopup() {
  deleteTarget.value = null
}

async function confirmDelete() {
  if (!deleteTarget.value) return

  try {
    const response = await fetch(`${API_URL}/api/posts/${deleteTarget.value.id}`, {
      method: 'DELETE',
      credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '게시글 삭제에 실패했습니다.')
    clearPostLists()

    posts.value = posts.value.filter((post) => post.id !== deleteTarget.value.id)
    closeDeletePopup()
  } catch (error) {
    errorMessage.value = error.message
  }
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

onMounted(() => {
  fetchPosts()
  fetchActivity()
})
</script>

<template>
  <main class="my-page">
    <header class="topbar">
      <button class="back-button" @click="router.push('/home')">
        <ArrowLeft :size="20" />
      </button>
      <h1>마이페이지</h1>
    </header>

    <section class="page-content">
      <div class="view-tabs">
        <button type="button" :class="{ active: activeTab === 'mine' }" @click="selectTab('mine')">
          내 글
        </button>
        <button type="button" :class="{ active: activeTab === 'responses' }" @click="selectTab('responses')">
          내 리스폰스
        </button>
        <button type="button" :class="{ active: activeTab === 'saved' }" @click="selectTab('saved')">
          저장한 글
        </button>
      </div>

      <section v-if="activeTab === 'mine'" class="activity-calendar">
        <div class="calendar-heading">
          <h2>활동 캘린더 <small>1인 1주 3지 7리</small></h2>
          <div v-if="selectedWeek" class="calendar-week-controls">
            <button type="button" :disabled="selectedWeekIndex === 0" aria-label="이전 주" @click="moveWeek(-1)">
              <ChevronLeft :size="18" />
            </button>
            <strong>{{ selectedWeek.label }}</strong>
            <button type="button" :disabled="selectedWeekIndex === activityWeeks.length - 1" aria-label="다음 주" @click="moveWeek(1)">
              <ChevronRight :size="18" />
            </button>
          </div>
        </div>
        <div v-if="selectedWeek" class="calendar-days">
          <article
            v-for="day in selectedWeekDays"
            :key="day.date"
            :class="['calendar-day', day.week_status, { selected: selectedDate === day.date }]"
            role="button"
            tabindex="0"
            :aria-label="`${formatCalendarDay(day.date)} 기준 글 보기`"
            @click="selectCalendarDate(day.date)"
            @keydown.enter="selectCalendarDate(day.date)"
          >
            <strong>{{ formatCalendarDay(day.date) }}</strong>
            <span>일지 {{ day.journals }} · 리스폰스 {{ day.responses }}</span>
            <small>{{ day.topics.length ? day.topics.join(', ') : '활동 없음' }}</small>
          </article>
        </div>
        <p v-else class="empty-calendar">아직 활동 기록이 없습니다.</p>
        <p v-if="selectedDate" class="calendar-filter-status">
          {{ formatCalendarDay(selectedDate) }}에 작성된 글을 표시 중입니다.
          <button type="button" @click="selectCalendarDate(selectedDate)">전체 보기</button>
        </p>
      </section>

      <div class="topic-list">
        <button :class="{ active: selectedTopic === '' }" @click="selectTopic('')">전체</button>
        <button
          v-for="topic in topics"
          :key="topic"
          :class="{ active: selectedTopic === topic }"
          @click="selectTopic(topic)"
        >
          {{ topic }}
        </button>
      </div>

      <div v-if="loading" class="state-message">게시글을 불러오는 중...</div>

      <div v-else-if="errorMessage" class="state-message error">
        {{ errorMessage }}
        <button @click="fetchPosts()">다시 시도</button>
      </div>

      <div v-else-if="posts.length === 0" class="empty-state">
        <template v-if="activeTab === 'saved'">
          <Bookmark :size="35" />
          <strong>저장한 글이 없습니다.</strong>
          <span>글 아래의 저장 버튼을 누르면 여기에 모입니다.</span>
        </template>
        <template v-else-if="activeTab === 'responses'">
          <MessageCircle :size="35" />
          <strong>작성한 리스폰스가 없습니다.</strong>
          <span>다른 회원의 글에 리스폰스를 달면 원글과 함께 여기에 모입니다.</span>
        </template>
        <template v-else>
          <MessageCircle :size="35" />
          <strong>작성한 글이 없습니다.</strong>
        </template>
      </div>

      <div v-else class="post-list">
        <article v-for="{ post, preview } in postsForList" :key="post.id" :class="['post-card', { 'unrecognized-post': activeTab === 'mine' && post.journal_recognized === false }]">
          <div class="post-main" @click="openPost(post.id)">
            <div class="post-top">
              <div class="post-badges">
                <span
                  v-for="(topic, index) in preview.shown"
                  :key="topic"
                  class="topic-badge"
                  :class="{ primary: index === 0 }"
                >
                  {{ topic }}
                </span>
                <span
                  v-if="preview.hidden.length"
                  class="topic-badge"
                  :title="preview.hidden.join(', ')"
                >
                  +{{ preview.hidden.length }}
                </span>
                <span v-if="post.sensitive_types?.length" class="sensitive-badge">민감</span>
              </div>
              <span class="post-date">{{ formatDate(post.created_at) }}</span>
            </div>

            <h2><PostTypeLabel :type="post.post_type" />{{ post.title }}</h2>
            <p v-if="!post.sensitive_types?.length" class="post-preview">{{ toPlainText(post.content) }}</p>

            <div v-if="post.my_response" class="my-response">
              <strong>내 리스폰스 · {{ post.my_response.recognized ? '인정' : '미인정' }}</strong>
              <p>{{ post.my_response.content }}</p>
            </div>

            <div class="post-bottom">
              <div class="author">
                <img v-if="post.author_image" :src="profileImageSrc(post.author_image)" alt="" />
                <div v-else class="mini-avatar"><UserRound :size="14" /></div>
                <span>{{ post.author_name || post.author_email?.split('@')[0] || '사용자' }}</span>
              </div>

              <div class="post-meta">
                <span><MessageCircle :size="15" />{{ post.comment_count }}</span>
                <span><Eye :size="15" />{{ post.read_count || 0 }}</span>
                <span v-if="activeTab === 'mine'" class="unrecognized-count"><ThumbsDown :size="15" />{{ post.unrecognized_count || 0 }}</span>
                <ChevronRight :size="17" />
              </div>
            </div>
          </div>

          <div v-if="activeTab === 'saved'" class="post-actions">
            <button type="button" class="edit-button" @click.stop="removeBookmark(post.id)">
              <BookmarkX :size="15" /> 저장 취소
            </button>
          </div>
          <div v-else-if="activeTab === 'mine'" class="post-actions">
            <button type="button" class="edit-button" @click.stop="editPost(post.id)">
              <Pencil :size="15" /> 수정
            </button>
            <button type="button" class="delete-button" @click.stop="openDeletePopup(post)">
              <Trash2 :size="15" /> 삭제
            </button>
          </div>
        </article>
      </div>
      <button v-if="hasMore && !loading" class="load-more-button" type="button" :disabled="loadingMore" @click="fetchPosts(true)">
        {{ loadingMore ? '불러오는 중...' : '더 불러오기' }}
      </button>
    </section>

    <div v-if="deleteTarget" class="modal-backdrop" @click.self="closeDeletePopup">
      <section class="delete-modal" role="dialog" aria-modal="true" aria-label="게시글 삭제 확인">
        <button class="modal-close" type="button" @click="closeDeletePopup" aria-label="닫기">
          <X :size="18" />
        </button>
        <Trash2 :size="28" class="modal-icon" />
        <h2>게시글을 삭제할까요?</h2>
        <p>「{{ deleteTarget.title }}」 게시글과 댓글이 모두 삭제됩니다.</p>
        <div class="modal-actions">
          <button type="button" class="cancel-button" @click="closeDeletePopup">취소</button>
          <button type="button" class="confirm-delete-button" @click="confirmDelete">삭제</button>
        </div>
      </section>
    </div>
  </main>
</template>

<style scoped>
* {
  box-sizing: border-box;
}
.my-page {
  min-height: 100vh;
  background: transparent;
  color: var(--color-text);
}
.topbar {
  height: 66px;
  padding: 0 22px;
  background: var(--color-surface);
  border-bottom: var(--border-width) var(--border-style) var(--color-border);
  display: flex;
  align-items: center;
  gap: 12px;
  border-image: var(--topbar-frame);
}
.topbar h1 {
  font-size: 18px;
}
.back-button {
  width: 38px;
  height: 38px;
  border: 0;
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-surface-muted);
  display: grid;
  place-items: center;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}
.page-content {
  max-width: 850px;
  margin: 0 auto;
  padding: 35px 20px 70px;
}
.view-tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 18px;
  border-bottom: var(--border-width) var(--border-style) var(--color-border);
}
.view-tabs button {
  padding: 10px 14px;
  border: 0;
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
  background: transparent;
  color: var(--color-text-muted);
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
}
.view-tabs button.active {
  border-bottom-color: var(--color-primary);
  color: var(--color-text);
}
.activity-calendar {
  margin-bottom: 24px;
  padding: 18px;
  background: var(--color-bg);
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(14px * var(--radius-scale));
}
.activity-calendar h2 {
  margin: 0;
  font-size: 16px;
}
.calendar-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 13px;
}
.calendar-week-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--color-text);
  font-size: 13px;
  white-space: nowrap;
}
.calendar-week-controls button {
  width: 30px;
  height: 30px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-link);
  display: grid;
  place-items: center;
  cursor: pointer;
  border-image: var(--small-button-frame);
}
.calendar-week-controls button:disabled {
  color: var(--color-text-subtle);
  cursor: default;
}
.activity-calendar h2 small {
  margin-left: 6px;
  color: var(--color-text-muted);
  font-size: 11px;
  font-weight: 400;
}
.calendar-days {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
}
.calendar-day {
  padding: 10px;
  border-radius: calc(9px * var(--radius-scale));
  background: var(--color-surface);
  border: var(--border-width) var(--border-style) var(--color-border);
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 11px;
  cursor: pointer;
}
.calendar-day.selected {
  outline: 2px solid var(--color-primary);
  outline-offset: 1px;
}
.calendar-day.complete {
  background: var(--color-primary-soft);
  border-color: var(--color-primary-soft-border);
}
.calendar-day.incomplete {
  background: var(--color-danger-soft);
  border-color: var(--color-danger-soft-border);
}
.calendar-day span {
  color: var(--color-text-secondary);
}
.calendar-day small {
  color: var(--color-text-muted);
  overflow-wrap: anywhere;
}
.empty-calendar {
  margin: 0;
  color: var(--color-text-subtle);
  text-align: center;
}
.calendar-filter-status {
  margin: 12px 0 0;
  color: var(--color-text-muted);
  font-size: 12px;
}
.calendar-filter-status button {
  margin-left: 6px;
  border: 0;
  background: transparent;
  color: var(--color-link);
  cursor: pointer;
  font-size: inherit;
}
.topic-list {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding: 2px 0 15px;
  scrollbar-width: none;
}
.topic-list::-webkit-scrollbar {
  display: none;
}
.topic-list button {
  flex-shrink: 0;
  border: var(--border-width) var(--border-style) var(--color-border);
  background: var(--color-surface);
  color: var(--color-text-muted);
  border-radius: calc(20px * var(--radius-scale));
  padding: 8px 13px;
  font-size: 12px;
  cursor: pointer;
  border-image: var(--small-button-frame);
}
.topic-list button.active {
  background: var(--color-text);
  border-color: var(--color-text);
  color: var(--color-surface);
}
.post-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.load-more-button {
  display: block;
  margin: 18px auto 0;
  min-width: 130px;
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-primary-soft);
  color: var(--color-link);
  padding: 9px 14px;
  cursor: pointer;
  font-size: 12px;
  border: 0 solid;
  border-image: var(--small-button-frame);
}
.load-more-button:disabled {
  opacity: .6;
  cursor: default;
}
.post-card {
  position: relative;
  background: var(--color-surface);
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(15px * var(--radius-scale));
  box-shadow: var(--shadow-surface);
  padding: 18px;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 14px;
  transition:
    border-color 0.15s,
    transform 0.15s;
  border-image: var(--frame);
  background-image: var(--surface-image);
}
.post-card:hover {
  border-color: var(--color-primary-soft-border);
  transform: translateY(-1px);
}
.post-card.unrecognized-post {
  opacity: 0.45;
}
.post-card.unrecognized-post:hover {
  opacity: 0.62;
}
.post-main {
  min-width: 0;
  cursor: pointer;
}
.post-top,
.post-bottom,
.post-meta,
.author {
  display: flex;
  align-items: center;
}
.post-top {
  justify-content: space-between;
  gap: 10px;
}
.post-badges {
  display: flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
}
.topic-badge {
  padding: 5px 9px;
  border-radius: calc(7px * var(--radius-scale));
  background: var(--color-primary-soft);
  color: var(--color-link);
  font-size: 11px;
  border: 0 solid;
  border-image: var(--badge-frame);
}
.sensitive-badge {
  padding: 3px 8px;
  border: var(--border-width) var(--border-style) var(--color-warning-soft-border);
  border-radius: calc(999px * var(--radius-scale));
  background: var(--color-warning-soft);
  color: var(--color-warning);
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}
.post-date {
  color: var(--color-text-subtle);
  font-size: 11px;
}
.post-card h2 {
  font-size: 17px;
  margin: 13px 0 8px;
}
.post-preview {
  color: var(--color-text-muted);
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow-wrap: anywhere;
}
.my-response {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: calc(9px * var(--radius-scale));
  background: var(--color-surface-muted);
  color: var(--color-text);
  font-size: 13px;
}
.my-response strong {
  color: var(--color-text-muted);
  font-size: 11px;
}
.my-response p {
  margin: 4px 0 0;
  line-height: 1.6;
  white-space: pre-wrap;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow-wrap: anywhere;
}
.post-bottom {
  justify-content: space-between;
  margin-top: 17px;
}
.author {
  gap: 7px;
  color: var(--color-text-muted);
  font-size: 12px;
}
.author img,
.mini-avatar {
  width: 24px;
  height: 24px;
  border-radius: var(--radius-avatar);
  object-fit: cover;
  border: 0 solid;
  border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(24px * var(--avatar-outset)) stretch;
  box-shadow: 0 0 0 calc(24px * var(--avatar-outset)) transparent;
}
.mini-avatar {
  display: grid;
  place-items: center;
  background: var(--color-divider);
  color: var(--color-text-muted);
}
.post-meta {
  gap: 8px;
  color: var(--color-text-subtle);
}
.post-meta span {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
}
.unrecognized-count {
  color: var(--color-danger);
}
.post-actions {
  display: flex;
  align-items: center;
  gap: 7px;
}
.post-actions button {
  height: 38px;
  border: 0;
  border-radius: calc(9px * var(--radius-scale));
  padding: 0 10px;
  display: flex;
  align-items: center;
  gap: 5px;
  cursor: pointer;
  font-size: 12px;
  font-weight: 700;
  border: 0 solid;
  border-image: var(--small-button-frame);
}
.edit-button {
  background: var(--color-primary-soft);
  color: var(--color-link);
}
.delete-button {
  background: var(--color-danger-soft);
  color: var(--color-danger);
}
.state-message,
.empty-state {
  text-align: center;
  padding: 65px 15px;
  color: var(--color-text-subtle);
}
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}
.empty-state strong {
  color: var(--color-text-secondary);
}
.state-message button {
  border: 0;
  background: var(--color-primary-soft);
  color: var(--color-link);
  padding: 9px 14px;
  border-radius: calc(8px * var(--radius-scale));
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}
.error {
  color: var(--color-danger);
}
.modal-backdrop {
  position: fixed;
  z-index: 30;
  inset: 0;
  background: var(--color-overlay);
  display: grid;
  place-items: center;
  padding: 20px;
}
.delete-modal {
  position: relative;
  width: min(420px, 100%);
  background: var(--color-surface);
  border-radius: calc(18px * var(--radius-scale));
  padding: 28px;
  text-align: center;
  box-shadow: 0 20px 55px rgba(15, 23, 42, 0.24);
}
.modal-close {
  position: absolute;
  right: 14px;
  top: 14px;
  width: 34px;
  height: 34px;
  border: 0;
  border-radius: calc(9px * var(--radius-scale));
  background: var(--color-surface-muted);
  display: grid;
  place-items: center;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}
.modal-icon {
  color: var(--color-danger);
  margin: 4px auto 12px;
}
.delete-modal h2 {
  margin: 0 0 8px;
  font-size: 18px;
}
.delete-modal p {
  margin: 0;
  color: var(--color-text-muted);
  font-size: 13px;
  line-height: 1.6;
}
.modal-actions {
  display: flex;
  gap: 8px;
  margin-top: 22px;
}
.modal-actions button {
  flex: 1;
  height: 44px;
  border: 0;
  border-radius: calc(10px * var(--radius-scale));
  font-weight: 700;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}
.cancel-button {
  background: var(--color-surface-muted);
  color: var(--color-text-secondary);
}
.confirm-delete-button {
  background: var(--color-danger);
  color: var(--color-on-danger);
}
@media (max-width: 600px) {
  .calendar-heading {
    align-items: flex-start;
    flex-direction: column;
  }
  .calendar-week-controls {
    width: 100%;
    justify-content: space-between;
  }
  .calendar-days {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .page-content {
    padding: 28px 14px 50px;
  }
  .post-card {
    grid-template-columns: 1fr;
  }
  .post-actions {
    justify-content: flex-end;
  }
}
</style>
