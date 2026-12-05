<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, MessageCircle, UserRound, ChevronRight } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const API_URL = 'http://localhost:5000'

const profile = ref(null)
const posts = ref([])
const topics = ref([])
const selectedTopic = ref('')
const loading = ref(true)
const errorMessage = ref('')

async function fetchProfile() {
  loading.value = true
  errorMessage.value = ''

  try {
    const query = selectedTopic.value ? `?topic=${encodeURIComponent(selectedTopic.value)}` : ''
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
    posts.value = data.posts
    topics.value = data.topics

    if (profile.value.is_me) {
      router.replace('/my')
    }
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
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
        <img v-if="profile.profile_image" :src="profile.profile_image" class="profile-image" alt="프로필 사진" />
        <div v-else class="profile-image default-profile"><UserRound :size="46" /></div>
        <h2>{{ profile.name || '이름 없음' }}</h2>
        <p>
          HCU {{ profile.hcu_generation || '-' }}기 · 청운지림 {{ profile.jirim_generation || '-' }}기
        </p>
      </div>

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
            <span class="topic-badge">{{ post.topic }}</span>
            <span class="post-date">{{ formatDate(post.created_at) }}</span>
          </div>
          <h2>{{ post.title }}</h2>
          <p class="post-preview">{{ post.content }}</p>
          <div class="post-bottom">
            <div class="author">
              <img v-if="profile.profile_image" :src="profile.profile_image" alt="" />
              <div v-else class="mini-avatar"><UserRound :size="14" /></div>
              <span>{{ profile.name || '이름 없음' }}</span>
            </div>
            <div class="post-meta">
              <span><MessageCircle :size="15" />{{ post.comment_count }}</span>
              <ChevronRight :size="17" />
            </div>
          </div>
        </article>
      </div>
    </section>
  </main>
</template>

<style scoped>
* { box-sizing: border-box; }
.profile-page { min-height: 100vh; background: #f8fafc; color: #172033; }
.topbar { height: 66px; padding: 0 22px; background: white; border-bottom: 1px solid #e8edf3; display: flex; align-items: center; gap: 12px; }
.topbar h1 { font-size: 18px; }
.back-button { width: 38px; height: 38px; border: 0; border-radius: 10px; background: #f1f5f9; display: grid; place-items: center; cursor: pointer; }
.profile-content { max-width: 850px; margin: 0 auto; padding: 35px 20px 70px; }
.profile-header { display: flex; flex-direction: column; align-items: center; margin-bottom: 30px; }
.profile-image { width: 112px; height: 112px; border-radius: 50%; object-fit: cover; border: 1px solid #e5e7eb; }
.default-profile { display: grid; place-items: center; background: #edf2f7; color: #64748b; }
.profile-header h2 { margin: 14px 0 5px; font-size: 20px; }
.profile-header p { margin: 0; color: #94a3b8; font-size: 12px; }
.topic-list { display: flex; gap: 8px; overflow-x: auto; padding: 2px 0 15px; scrollbar-width: none; }
.topic-list::-webkit-scrollbar { display: none; }
.topic-list button { flex-shrink: 0; border: 1px solid #e2e8f0; background: white; color: #64748b; border-radius: 20px; padding: 8px 13px; font-size: 12px; cursor: pointer; }
.topic-list button.active { background: #172033; border-color: #172033; color: white; }
.post-list { display: flex; flex-direction: column; gap: 12px; }
.post-card { background: white; border: 1px solid #e8edf3; border-radius: 15px; padding: 18px; cursor: pointer; transition: border-color .15s, transform .15s; }
.post-card:hover { border-color: #b8c9e3; transform: translateY(-1px); }
.post-top, .post-bottom, .post-meta, .author { display: flex; align-items: center; }
.post-top { justify-content: space-between; gap: 10px; }
.topic-badge { padding: 5px 9px; border-radius: 7px; background: #eff6ff; color: #2563eb; font-size: 11px; }
.post-date { color: #94a3b8; font-size: 11px; }
.post-card h2 { font-size: 17px; margin: 13px 0 8px; }
.post-preview { color: #64748b; font-size: 13px; line-height: 1.6; white-space: pre-wrap; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow-wrap: anywhere; }
.post-bottom { justify-content: space-between; margin-top: 17px; }
.author { gap: 7px; color: #64748b; font-size: 12px; }
.author img, .mini-avatar { width: 24px; height: 24px; border-radius: 50%; object-fit: cover; }
.mini-avatar { display: grid; place-items: center; background: #edf2f7; color: #64748b; }
.post-meta { display: flex; gap: 8px; color: #94a3b8; }
.post-meta span { display: flex; align-items: center; gap: 5px; font-size: 12px; }
.state-message, .empty-state { text-align: center; padding: 65px 15px; color: #94a3b8; }
.empty-state { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.empty-state strong { color: #475569; }
.state-message button { border: 0; background: #eff6ff; color: #2563eb; padding: 9px 14px; border-radius: 8px; cursor: pointer; }
.error { color: #dc2626; }
@media (max-width: 480px) { .topbar { padding: 0 15px; } .profile-content { padding: 28px 14px 50px; } .post-card { padding: 15px; } }
</style>
