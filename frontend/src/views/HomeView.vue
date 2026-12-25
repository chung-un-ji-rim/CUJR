<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import PostTypeLabel from '../components/PostTypeLabel.vue'
import { previewTopics } from '../topics'
import { toPlainText } from '../markdown'
import AppLogo from '../components/AppLogo.vue'
import {
  Plus,
  MessageCircle,
  UserRound,
  Settings,
  LogOut,
  Shield,
  Eye,
  CalendarDays,
  ChevronRight,
  Menu,
  House,
  Megaphone,
  FolderOpen,
  TreeDeciduous,
  Gamepad2,
  Palette,
  Newspaper,
  Search,
  X,
} from 'lucide-vue-next'
import { API_URL, profileImageSrc } from '../config'
import { fetchMe, clearMe } from '../me'
import { checkEquippedSkin } from '../inventory'
import { getPostList, savePostList, postListVersion } from '../postListCache'

const router = useRouter()
const route = useRoute()

const email = ref('')
const name = ref('')
const profileImage = ref('')
const isAdmin = ref(false)
const isCurator = ref(false)
const currentUserHash = ref('')

const posts = ref([])
const postsForList = computed(() =>
  posts.value
    .filter((post) => !post.is_notice)
    .map((post) => ({ post, preview: previewTopics(post) })),
)
const topics = ref([])
const selectedTopic = ref('')
const loading = ref(true)
const errorMessage = ref('')
const settingsOpen = ref(false)
const menuOpen = ref(false)
const hasMore = ref(false)
const loadingMore = ref(false)
const selectedDate = ref('')
const totalCount = ref(0)
let latestRequest = 0
let listSavedAt = 0 // 지금 목록의 첫 페이지를 받은 시각

// 검색어와 범위는 주소(?q=검색어&in=title)에 남겨, 글을 보고 뒤로 와도 결과가 유지되게 한다
const SEARCH_FIELDS = [
  { value: '', label: '전체' },
  { value: 'title', label: '제목' },
  { value: 'content', label: '내용' },
  { value: 'author', label: '작성자' },
  { value: 'tag', label: '태그' },
]
const searchQuery = computed(() => String(route.query.q || '').trim())
const searchField = computed(() => String(route.query.in || ''))
const searchInput = ref(searchQuery.value)
const searchFieldInput = ref(searchField.value)

async function fetchUser() {
  const data = await fetchMe().catch(() => null)

  if (!data) {
    router.replace('/')
    return false
  }

  email.value = data.email
  name.value = data.name || data.email.split('@')[0]
  profileImage.value = data.profile_image || ''
  isAdmin.value = data.is_admin
  isCurator.value = data.is_curator
  currentUserHash.value = data.user_hash

  return true
}

async function fetchPosts(append = false) {
  const requestId = ++latestRequest
  const version = postListVersion()
  errorMessage.value = ''

  const params = new URLSearchParams()
  if (selectedTopic.value) params.set('topic', selectedTopic.value)
  if (selectedDate.value) params.set('at', selectedDate.value)
  if (searchQuery.value) {
    params.set('q', searchQuery.value)
    if (searchField.value) params.set('in', searchField.value)
  }
  const listKey = params.toString()

  const saved = append ? null : getPostList(listKey)
  if (saved) {
    posts.value = saved.posts
    topics.value = saved.topics
    hasMore.value = saved.hasMore
    totalCount.value = saved.totalCount
    listSavedAt = saved.savedAt
    loading.value = false
    loadingMore.value = false
    return
  }

  if (append) loadingMore.value = true
  else {
    loading.value = true
    loadingMore.value = false
  }

  try {
    if (append) params.set('offset', posts.value.length)
    const query = params.toString() ? `?${params.toString()}` : ''

    const response = await fetch(`${API_URL}/api/posts${query}`, {
      credentials: 'include',
    })

    if (response.status === 401) {
      clearMe()
      router.replace('/')
      return
    }

    const data = await response.json()
    // 그 사이 검색어나 주제를 바꿨으면 늦게 온 응답은 버린다
    if (requestId !== latestRequest) return

    if (!response.ok) {
      throw new Error(data.error || '게시글을 불러오지 못했습니다.')
    }

    posts.value = append ? [...posts.value, ...data.posts] : data.posts
    topics.value = data.topics
    hasMore.value = data.has_more === true
    totalCount.value = data.total_count
    if (!append) listSavedAt = Date.now()
    savePostList(
      listKey,
      version,
      {
        posts: posts.value,
        topics: topics.value,
        hasMore: hasMore.value,
        totalCount: totalCount.value,
      },
      listSavedAt,
    )
  } catch (error) {
    if (requestId === latestRequest) errorMessage.value = error.message
  } finally {
    if (requestId === latestRequest) {
      loading.value = false
      loadingMore.value = false
    }
  }
}

function submitSearch() {
  const q = searchInput.value.trim()
  if (!q) return clearSearch()
  router.push({ query: { q, ...(searchFieldInput.value && { in: searchFieldInput.value }) } })
}

function clearSearch() {
  searchInput.value = ''
  if (searchQuery.value) router.push({ query: {} })
}

watch([searchQuery, searchField], () => {
  if (route.name !== 'home') return // 다른 화면으로 나가는 중
  searchInput.value = searchQuery.value
  searchFieldInput.value = searchField.value
  fetchPosts()
})

function selectTopic(topic) {
  selectedTopic.value = topic
  fetchPosts()
}

function selectDate(date) {
  selectedDate.value = date
  fetchPosts()
}

function openPost(postId) {
  router.push(`/post/${postId}`)
}

function writePost() {
  router.push('/post/write')
}

// 메뉴와 설정은 같은 자리에 열리므로 하나만 열어 둔다
function toggleMenu() {
  menuOpen.value = !menuOpen.value
  settingsOpen.value = false
}

function toggleSettings() {
  settingsOpen.value = !settingsOpen.value
  menuOpen.value = false
}

function openHome() {
  menuOpen.value = false
  router.push('/home')
}

function openMyPage() {
  menuOpen.value = false
  router.push('/my')
}

function openInventory() {
  menuOpen.value = false
  router.push('/inventory')
}

function openAccount() {
  settingsOpen.value = false
  router.push('/account')
}

function openWanjang() {
  settingsOpen.value = false
  router.push('/wanjang')
}

function openCurator() {
  settingsOpen.value = false
  router.push('/curator')
}

async function logout() {
  await fetch(`${API_URL}/auth/logout`, {
    method: 'POST',
    credentials: 'include',
  })

  clearMe()
  router.replace('/')
}

function formatDate(value) {
  if (!value) return ''

  const date = new Date(value)

  return date.toLocaleString('ko-KR', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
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

onMounted(async () => {
  const authenticated = await fetchUser()

  if (authenticated) {
    checkEquippedSkin() // 회수된 테마를 쓰고 있으면 기본 테마로 되돌린다
    await fetchPosts()
  }
})
</script>

<template>
  <main class="home-page">
    <header class="topbar">
      <button type="button" class="brand" aria-label="청운지림 홈" @click="router.push('/home')">
        <AppLogo height="44px" />
      </button>

      <div class="user-area">
        <div
          class="user-info"
          role="button"
          tabindex="0"
          @click="router.push('/my')"
          @keydown.enter="router.push('/my')"
        >
          <div class="user-text">
            <strong>{{ name }}</strong>
            <span>{{ email }}</span>
          </div>

          <img v-if="profileImage" :src="profileImageSrc(profileImage)" class="avatar" alt="프로필 사진" />

          <div v-else class="avatar default-avatar">
            <UserRound :size="20" />
          </div>
        </div>

        <button
          class="settings-button"
          aria-label="메뉴"
          :aria-expanded="menuOpen"
          @click="toggleMenu"
        >
          <Menu :size="20" />
        </button>

        <button class="settings-button" @click="toggleSettings" aria-label="설정">
          <Settings :size="20" />
        </button>

        <div v-if="menuOpen" class="settings-menu">
          <button @click="openHome">
            <House :size="16" />
            홈
          </button>

          <button @click="openMyPage">
            <UserRound :size="16" />
            마이페이지
          </button>

          <button @click="openInventory">
            <Palette :size="16" />
            꾸미기
          </button>

          <!-- 아직 페이지가 없는 항목 -->
          <button disabled>
            <Newspaper :size="16" />
            Weekly 모음
            <span class="coming-soon">준비 중</span>
          </button>

          <button disabled>
            <TreeDeciduous :size="16" />
            지림
            <span class="coming-soon">준비 중</span>
          </button>

          <button disabled>
            <Megaphone :size="16" />
            공지사항
            <span class="coming-soon">준비 중</span>
          </button>

          <button disabled>
            <FolderOpen :size="16" />
            자료실
            <span class="coming-soon">준비 중</span>
          </button>

          <button disabled>
            <CalendarDays :size="16" />
            캘린더
            <span class="coming-soon">준비 중</span>
          </button>

          <button disabled>
            <Gamepad2 :size="16" />
            미니게임
            <span class="coming-soon">준비 중</span>
          </button>
        </div>

        <div v-if="settingsOpen" class="settings-menu">
          <button @click="openAccount">
            <UserRound :size="16" />
            계정 설정
          </button>

          <button v-if="isAdmin" @click="openWanjang">
            <Shield :size="16" />
            완장
          </button>

          <button
            v-if="isCurator"
            @click="openCurator"
          >
            <Shield :size="16" />
            큐레이터 페이지
          </button>

          <div class="menu-divider"></div>

          <button class="logout" @click="logout">
            <LogOut :size="16" />
            로그아웃
          </button>
        </div>
      </div>
    </header>

    <section class="page-content">
      <div class="page-heading">
        <div>
          <h1>게시글</h1>
          <p>생각과 지식을 자유롭게 나누는 공간</p>
        </div>

        <label
          class="calendar-button"
          aria-label="날짜 선택"
        >
          <CalendarDays :size="20" />
          <input
            type="date"
            :value="selectedDate"
            aria-label="날짜 선택"
            @change="selectDate($event.target.value)"
          />
        </label>

        <button class="write-button" @click="writePost">
          <Plus :size="18" />
          글쓰기
        </button>
      </div>

      <form class="search-box" role="search" @submit.prevent="submitSearch">
        <select v-model="searchFieldInput" aria-label="검색 범위">
          <option v-for="field in SEARCH_FIELDS" :key="field.value" :value="field.value">
            {{ field.label }}
          </option>
        </select>
        <input
          v-model="searchInput"
          type="text"
          enterkeyhint="search"
          placeholder="글 검색 (#태그)"
          aria-label="글 검색"
        />
        <button v-if="searchInput" type="button" aria-label="검색어 지우기" @click="clearSearch">
          <X :size="17" />
        </button>
        <button type="submit" aria-label="검색"><Search :size="18" /></button>
      </form>

      <p v-if="searchQuery && !loading && !errorMessage" class="selected-date-info">
        ‘{{ searchQuery }}’ 검색 결과 {{ totalCount }}개
      </p>
      <p v-if="selectedDate" class="selected-date-info">{{ selectedDate }}에 작성된 글</p>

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

      <div v-if="posts.some((post) => post.is_notice)" class="notice-list">
        <article
          v-for="post in posts.filter((post) => post.is_notice)"
          :key="`notice-${post.id}`"
          class="notice-card"
          @click="openPost(post.id)"
        >
          <span class="notice-topic">공지</span>
          <strong><PostTypeLabel :type="post.post_type" />{{ post.title }}</strong>
        </article>
      </div>

      <div v-if="loading" class="state-message">게시글을 불러오는 중...</div>

      <div v-else-if="errorMessage" class="state-message error">
        {{ errorMessage }}
        <button @click="fetchPosts()">다시 시도</button>
      </div>

      <div v-else-if="posts.length === 0 && searchQuery" class="empty-state">
        <Search :size="35" />
        <strong>검색 결과가 없습니다.</strong>
        <span>낱말을 줄이거나 검색 범위를 바꿔 보세요.</span>
        <button @click="clearSearch">검색 지우기</button>
      </div>

      <div v-else-if="posts.length === 0" class="empty-state">
        <MessageCircle :size="35" />
        <strong>아직 작성된 글이 없습니다.</strong>
        <span>첫 번째 게시글을 작성해 보세요.</span>
        <button @click="writePost">글 작성하기</button>
      </div>

      <div v-else class="post-list">
        <article v-for="{ post, preview } in postsForList" :key="post.id" class="post-card" @click="openPost(post.id)">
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

          <p v-if="!post.sensitive_types?.length" class="post-preview">
            {{ toPlainText(post.content) }}
          </p>

          <div class="post-bottom">
            <div
              class="author"
              @click.stop="openAuthorProfile(post.author_hash, post.author_email)"
            >
              <img v-if="post.author_image" :src="profileImageSrc(post.author_image)" alt="" />
              <div v-else class="mini-avatar">
                <UserRound :size="14" />
              </div>
              <span>{{ post.author_name || post.author_email?.split('@')[0] || '사용자' }}</span>
            </div>

            <div class="post-meta">
              <span>
                <MessageCircle :size="15" />
                {{ post.comment_count }}
              </span>
              <span>
                <Eye :size="15" />
                {{ post.read_count || 0 }}
              </span>
              <ChevronRight :size="17" />
            </div>
          </div>
        </article>
      </div>
      <button v-if="hasMore && !loading" class="load-more-button" type="button" :disabled="loadingMore" @click="fetchPosts(true)">
        {{ loadingMore ? '불러오는 중...' : '더 불러오기' }}
      </button>
    </section>
  </main>
</template>

<style scoped>
* {
  box-sizing: border-box;
}

.home-page {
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
  justify-content: space-between;
  border-image: var(--topbar-frame);
}

.brand {
  display: inline-flex;
  align-items: center;
  padding: 0;
  border: 0;
  background: none;
  cursor: pointer;
}

.user-area {
  display: flex;
  align-items: center;
  gap: 12px;
  position: relative;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 9px;
  cursor: pointer;
}

.user-info:focus-visible {
  outline: 2px solid var(--color-primary-soft-border);
  outline-offset: 4px;
  border-radius: calc(10px * var(--radius-scale));
}

.user-text {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 3px;
}

.user-text strong {
  font-size: 13px;
}

.user-text span {
  font-size: 10px;
  color: var(--color-text-subtle);
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-avatar);
  object-fit: cover;
  border: 0 solid;
  border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(36px * var(--avatar-outset)) stretch;
  box-shadow: 0 0 0 calc(36px * var(--avatar-outset)) transparent;
}

.default-avatar,
.mini-avatar {
  display: grid;
  place-items: center;
  background: var(--color-divider);
  color: var(--color-text-muted);
}

.settings-button {
  width: 36px;
  height: 36px;
  border: 0;
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-surface-muted);
  display: grid;
  place-items: center;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.settings-menu {
  position: absolute;
  z-index: 5;
  right: 0;
  top: 45px;
  width: 185px;
  background: var(--color-surface);
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(12px * var(--radius-scale));
  padding: 6px;
  box-shadow: 0 8px 25px #0f172a18;
}

.settings-menu button {
  width: 100%;
  height: 39px;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 0 10px;
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  background: transparent;
  cursor: pointer;
  text-align: left;
  font-size: 13px;
  color: var(--color-text);
  white-space: nowrap;
}

.settings-menu button:hover {
  background: var(--color-surface-muted);
}

.settings-menu button:disabled {
  background: transparent;
  color: var(--color-text-muted);
  cursor: default;
}

.coming-soon {
  margin-left: auto;
  font-size: 11px;
}

.settings-menu .logout {
  color: var(--color-danger);
}

.menu-divider {
  height: 1px;
  background: var(--color-divider);
  margin: 5px;
}

.page-content {
  max-width: 850px;
  margin: 0 auto;
  padding: 35px 20px 70px;
}

.page-heading {
  display: grid;
  grid-template-columns: auto auto 1fr;
  align-items: center;
  gap: 12px;
  margin-bottom: 25px;
}
.calendar-button {
  justify-self: start;
  position: relative;
  width: 40px;
  height: 40px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: calc(9px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-link);
  padding: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  font-size: 12px;
  overflow: hidden;
  border-image: var(--small-button-frame);
}
.calendar-button input {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
}
.load-more-button {
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-primary-soft);
  color: var(--color-link);
  padding: 8px 12px;
  cursor: pointer;
  font-size: 12px;
  border: 0 solid;
  border-image: var(--small-button-frame);
}
.selected-date-info {
  margin: -4px 0 12px;
  color: var(--color-text-muted);
  font-size: 12px;
}

.page-heading h1 {
  font-size: 25px;
  margin: 0 0 7px;
}

.page-heading > div {
  justify-self: start;
  text-align: left;
}

.page-heading .write-button {
  justify-self: end;
}

.page-heading p {
  font-size: 13px;
  color: var(--color-text-subtle);
  margin: 0;
}

.write-button {
  height: 41px;
  padding: 0 15px;
  display: flex;
  align-items: center;
  gap: 6px;
  border: 0;
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-weight: 700;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--button-frame);
}

.search-box {
  height: 44px;
  margin-bottom: 14px;
  padding: 0 6px;
  display: flex;
  align-items: center;
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-surface);
}

.search-box:focus-within {
  border-color: var(--color-primary);
}

.search-box select,
.search-box input,
.search-box button {
  height: 100%;
  border: 0;
  outline: none;
  background: transparent;
  color: var(--color-text);
  font-size: 13px;
}

.search-box select {
  padding: 0 4px;
  color: var(--color-text-muted);
  cursor: pointer;
}

.search-box option {
  background: var(--color-surface);
  color: var(--color-text);
}

.search-box input {
  flex: 1;
  min-width: 0;
  padding: 0 8px;
}

.search-box button {
  width: 34px;
  padding: 0;
  display: grid;
  place-items: center;
  color: var(--color-text-muted);
  cursor: pointer;
}

.search-box select:focus-visible,
.search-box button:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: -4px;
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

.notice-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0 0 12px;
}

.notice-card {
  min-height: 54px;
  border: var(--border-width) var(--border-style) var(--color-primary-soft-border);
  border-radius: calc(12px * var(--radius-scale));
  background: var(--color-primary-soft);
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  cursor: pointer;
}

.notice-card:hover {
  background: var(--color-primary-soft);
}

.notice-topic {
  flex-shrink: 0;
  border-radius: calc(7px * var(--radius-scale));
  background: var(--color-primary-soft);
  color: var(--color-link);
  padding: 5px 8px;
  font-size: 11px;
  font-weight: 700;
}

.notice-card strong {
  min-width: 0;
  color: var(--color-link);
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sensitive-badge {
  color: var(--color-warning);
  background: var(--color-warning-soft);
  border: var(--border-width) var(--border-style) var(--color-warning-soft-border);
  border-radius: calc(999px * var(--radius-scale));
  padding: 3px 8px;
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}

.post-badges {
  display: flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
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
}
.load-more-button:disabled {
  opacity: .6;
  cursor: default;
}

.post-card {
  background: var(--color-surface);
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(15px * var(--radius-scale));
  box-shadow: var(--shadow-surface);
  padding: 18px;
  cursor: pointer;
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

.topic-badge {
  padding: 5px 9px;
  border-radius: calc(7px * var(--radius-scale));
  background: var(--color-primary-soft);
  color: var(--color-link);
  font-size: 11px;
  border: 0 solid;
  border-image: var(--badge-frame);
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

.post-bottom {
  justify-content: space-between;
  margin-top: 17px;
}

.author {
  gap: 7px;
  border: 0;
  background: transparent;
  padding: 0;
  color: var(--color-text-muted);
  cursor: pointer;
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
  font-size: 15px;
}

.empty-state span {
  font-size: 13px;
}

.empty-state button,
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

@media (max-width: 480px) {
  .topbar {
    padding: 0 15px;
  }

  .page-content {
    padding: 28px 14px 50px;
  }

  .user-text span {
    display: none;
  }

  .post-card {
    padding: 15px;
  }
}
</style>
