<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PostTypeLabel from '../components/PostTypeLabel.vue'
import { previewTopics } from '../topics'
import { toPlainText } from '../markdown'
import { ArrowLeft, Eye, MessageCircle, UserRound, ChevronRight } from 'lucide-vue-next'
import { API_URL, profileImageSrc } from '../config'

const route = useRoute()
const router = useRouter()

const profile = ref(null)
const posts = ref([])
const topics = ref([])
const selectedTopic = ref('')
const loading = ref(true)
const loadingMore = ref(false)
const hasMore = ref(false)
const errorMessage = ref('')

async function fetchProfile(append = false) {
  if (append) loadingMore.value = true
  else loading.value = true
  errorMessage.value = ''

  try {
    const params = new URLSearchParams()
    if (selectedTopic.value) params.set('topic', selectedTopic.value)
    if (append) params.set('offset', posts.value.length)
    const query = params.toString() ? `?${params.toString()}` : ''
    const response = await fetch(`${API_URL}/api/profiles/slug/${encodeURIComponent(route.params.profileSlug)}${query}`, {
      credentials: 'include',
    })

    if (response.status === 401) {
      router.replace('/')
      return
    }

    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '프로필을 불러오지 못했습니다.')

    profile.value = data.profile
    posts.value = append ? [...posts.value, ...data.posts] : data.posts
    topics.value = data.topics
    hasMore.value = data.has_more === true
    if (profile.value.is_me) {
      router.replace('/my')
    }
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
    loadingMore.value = false
  }
}

function selectTopic(topic) {
  selectedTopic.value = topic
  fetchProfile()
}

function openPost(postId) {
  router.push(`/post/${postId}`)
}

function formatDate(value) {
  if (!value) return ''
  return new Date(value).toLocaleString('ko-KR', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit',
    hour12: false,
  })
}

onMounted(fetchProfile)
</script>

<template>
  <main class="profile-page">
    <header class="topbar">
      <button class="back-button" @click="router.back()">
        <ArrowLeft :size="20" />
      </button>
      <h1>프로필</h1>
    </header>

    <section v-if="loading" class="state-message">프로필을 불러오는 중...</section>

    <section v-else-if="errorMessage" class="state-message error">
      {{ errorMessage }}
      <button @click="fetchProfile">다시 시도</button>
    </section>

    <section v-else-if="profile" class="profile-content">
      <div class="profile-header">
        <img v-if="profile.profile_image" :src="profileImageSrc(profile.profile_image)" class="profile-image" alt="프로필 사진" />
        <div v-else class="profile-image default-profile"><UserRound :size="46" /></div>
        <h2>{{ profile.name || profile.email?.split('@')[0] || '사용자' }}</h2>
        <p>
          HCU {{ profile.hcu_generation || '-' }}기 · 청운지림 {{ profile.jirim_generation || '-' }}기
        </p>
      </div>

      <section v-if="false" class="activity-calendar">
        <h2>활동 캘린더 <small>1인 1주 3지 7리</small></h2>
        <div class="calendar-days">
          <article v-for="day in activityDays" :key="day.date" :class="['calendar-day', day.week_status]">
            <strong>{{ day.date }}</strong>
            <span>일지 {{ day.journals }} · 리스폰스 {{ day.responses }}</span>
            <small>{{ day.topics.join(', ') }}</small>
          </article>
          <p v-if="activityDays.length === 0" class="empty-calendar">아직 활동 기록이 없습니다.</p>
        </div>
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

      <div v-if="posts.length === 0" class="empty-state">
        <MessageCircle :size="35" />
        <strong>작성한 글이 없습니다.</strong>
      </div>

      <div v-else class="post-list">
        <article v-for="post in posts" :key="post.id" class="post-card" @click="openPost(post.id)">
          <div class="post-top">
            <div class="post-badges">
              <span
                v-for="(topic, index) in previewTopics(post).shown"
                :key="topic"
                class="topic-badge"
                :class="{ primary: index === 0 }"
              >
                {{ topic }}
              </span>
              <span
                v-if="previewTopics(post).hidden.length"
                class="topic-badge"
                :title="previewTopics(post).hidden.join(', ')"
              >
                +{{ previewTopics(post).hidden.length }}
              </span>
              <span v-if="post.sensitive_types?.length" class="sensitive-badge">민감</span>
            </div>
            <span class="post-date">{{ formatDate(post.created_at) }}</span>
          </div>
          <h2><PostTypeLabel :type="post.post_type" />{{ post.title }}</h2>
          <p v-if="!post.sensitive_types?.length" class="post-preview">{{ toPlainText(post.content) }}</p>
          <div class="post-bottom">
            <div class="author">
              <img v-if="profile.profile_image" :src="profileImageSrc(profile.profile_image)" alt="" />
              <div v-else class="mini-avatar"><UserRound :size="14" /></div>
              <span>{{ profile.name || profile.email?.split('@')[0] || '사용자' }}</span>
            </div>
            <div class="post-meta">
              <span><MessageCircle :size="15" />{{ post.comment_count }}</span>
              <span><Eye :size="15" />{{ post.read_count || 0 }}</span>
              <ChevronRight :size="17" />
            </div>
          </div>
        </article>
      </div>
      <button v-if="hasMore && !loading" class="load-more-button" type="button" :disabled="loadingMore" @click="fetchProfile(true)">
        {{ loadingMore ? '불러오는 중...' : '더 불러오기' }}
      </button>
    </section>
  </main>
</template>

<style scoped>
* { box-sizing: border-box; }
.profile-page { min-height: 100vh; background: transparent; color: var(--color-text); }
.topbar { height: 66px; padding: 0 22px; background: var(--color-surface); border-bottom: var(--border-width) var(--border-style) var(--color-border); display: flex; align-items: center; gap: 12px; border-image: var(--topbar-frame); }
.topbar h1 { font-size: 18px; }
.back-button { width: 38px; height: 38px; border: 0; border-radius: calc(10px * var(--radius-scale)); background: var(--color-surface-muted); display: grid; place-items: center; cursor: pointer; border: 0 solid; border-image: var(--small-button-frame); }
.profile-content { max-width: 850px; margin: 0 auto; padding: 35px 20px 70px; }
.profile-header { display: flex; flex-direction: column; align-items: center; margin-bottom: 30px; }
.profile-image { width: 112px; height: 112px; margin-bottom: calc(112px * var(--avatar-outset) * var(--avatar-room)); border-radius: var(--radius-avatar); object-fit: cover; border: var(--border-width) var(--border-style) var(--color-border); border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(112px * var(--avatar-outset)) stretch; box-shadow: 0 0 0 calc(112px * var(--avatar-outset)) transparent; }
.default-profile { display: grid; place-items: center; background: var(--color-divider); color: var(--color-text-muted); }
.profile-header h2 { margin: 14px 0 5px; font-size: 20px; }
.profile-header p { margin: 0; color: var(--color-text-subtle); font-size: 12px; }
.activity-calendar { margin: 24px 0; padding: 18px; background: var(--color-bg); border: var(--border-width) var(--border-style) var(--color-border); border-radius: calc(14px * var(--radius-scale)); }
.activity-calendar h2 { margin: 0 0 13px; font-size: 16px; }
.activity-calendar h2 small { margin-left: 6px; color: var(--color-text-muted); font-size: 11px; font-weight: 400; }
.calendar-days { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; }
.calendar-day { padding: 10px; border-radius: calc(9px * var(--radius-scale)); background: var(--color-surface); border: var(--border-width) var(--border-style) var(--color-border); display: flex; flex-direction: column; gap: 5px; font-size: 11px; }
.calendar-day.complete { background: var(--color-primary-soft); border-color: var(--color-primary-soft-border); }
.calendar-day.incomplete { background: var(--color-danger-soft); border-color: var(--color-danger-soft-border); }
.calendar-day span { color: var(--color-text-secondary); }
.calendar-day small { color: var(--color-text-muted); overflow-wrap: anywhere; }
.empty-calendar { grid-column: 1 / -1; margin: 0; color: var(--color-text-subtle); text-align: center; }
.topic-list { display: flex; gap: 8px; overflow-x: auto; padding: 2px 0 15px; scrollbar-width: none; }
.topic-list::-webkit-scrollbar { display: none; }
.topic-list button { flex-shrink: 0; border: var(--border-width) var(--border-style) var(--color-border); background: var(--color-surface); color: var(--color-text-muted); border-radius: calc(20px * var(--radius-scale)); padding: 8px 13px; font-size: 12px; cursor: pointer; border-image: var(--small-button-frame); }
.topic-list button.active { background: var(--color-text); border-color: var(--color-text); color: var(--color-surface); }
.post-list { display: flex; flex-direction: column; gap: 12px; }
.load-more-button { display: block; margin: 18px auto 0; min-width: 130px; border: 0; border-radius: calc(8px * var(--radius-scale)); background: var(--color-primary-soft); color: var(--color-link); padding: 9px 14px; cursor: pointer; font-size: 12px; border: 0 solid; border-image: var(--small-button-frame); }
.load-more-button:disabled { opacity: .6; cursor: default; }
.post-card { background: var(--color-surface); border: var(--border-width) var(--border-style) var(--color-border); border-radius: calc(15px * var(--radius-scale)); box-shadow: var(--shadow-surface); padding: 18px; cursor: pointer; transition: border-color .15s, transform .15s; border-image: var(--frame); background-image: var(--surface-image); }
.post-card:hover { border-color: var(--color-primary-soft-border); transform: translateY(-1px); }
.post-top, .post-bottom, .post-meta, .author { display: flex; align-items: center; }
.post-top { justify-content: space-between; gap: 10px; }
.post-badges { display: flex; align-items: center; gap: 5px; min-width: 0; }
.topic-badge { padding: 5px 9px; border-radius: calc(7px * var(--radius-scale)); background: var(--color-primary-soft); color: var(--color-link); font-size: 11px; border: 0 solid; border-image: var(--badge-frame); }
.sensitive-badge { padding: 3px 8px; border: var(--border-width) var(--border-style) var(--color-warning-soft-border); border-radius: calc(999px * var(--radius-scale)); background: var(--color-warning-soft); color: var(--color-warning); font-size: 11px; font-weight: 700; white-space: nowrap; }
.post-date { color: var(--color-text-subtle); font-size: 11px; }
.post-card h2 { font-size: 17px; margin: 13px 0 8px; }
.post-preview { color: var(--color-text-muted); font-size: 13px; line-height: 1.6; white-space: pre-wrap; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow-wrap: anywhere; }
.post-bottom { justify-content: space-between; margin-top: 17px; }
.author { gap: 7px; color: var(--color-text-muted); font-size: 12px; }
.author img, .mini-avatar { width: 24px; height: 24px; border-radius: var(--radius-avatar); object-fit: cover; border: 0 solid; border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(24px * var(--avatar-outset)) stretch; box-shadow: 0 0 0 calc(24px * var(--avatar-outset)) transparent; }
.mini-avatar { display: grid; place-items: center; background: var(--color-divider); color: var(--color-text-muted); }
.post-meta { display: flex; gap: 8px; color: var(--color-text-subtle); }
.post-meta span { display: flex; align-items: center; gap: 5px; font-size: 12px; }
.state-message, .empty-state { text-align: center; padding: 65px 15px; color: var(--color-text-subtle); }
.empty-state { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.empty-state strong { color: var(--color-text-secondary); }
.state-message button { border: 0; background: var(--color-primary-soft); color: var(--color-link); padding: 9px 14px; border-radius: calc(8px * var(--radius-scale)); cursor: pointer; border: 0 solid; border-image: var(--small-button-frame); }
.error { color: var(--color-danger); }
@media (max-width: 480px) { .topbar { padding: 0 15px; } .profile-content { padding: 28px 14px 50px; } .post-card { padding: 15px; } }
</style>
