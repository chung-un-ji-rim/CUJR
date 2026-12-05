<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, MessageCircle, UserRound, Pencil, Trash2, ChevronRight, X } from 'lucide-vue-next'

const router = useRouter()
const API_URL = 'http://localhost:5000'

const posts = ref([])
const topics = ref([])
const selectedTopic = ref('')
const loading = ref(true)
const errorMessage = ref('')
const deleteTarget = ref(null)

async function fetchPosts() {
  loading.value = true
  errorMessage.value = ''

  try {
    const query = selectedTopic.value ? `?topic=${encodeURIComponent(selectedTopic.value)}` : ''
    const response = await fetch(`${API_URL}/api/my/posts${query}`, { credentials: 'include' })

    if (response.status === 401) {
      router.replace('/')
      return
    }

    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '내 게시글을 불러오지 못했습니다.')

    posts.value = data.posts
    topics.value = data.topics
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
  }
}

function selectTopic(topic) {
  selectedTopic.value = topic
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

    posts.value = posts.value.filter((post) => post.id !== deleteTarget.value.id)
    closeDeletePopup()
  } catch (error) {
    errorMessage.value = error.message
  }
}

function formatDate(value) {
  if (!value) return ''
  return new Date(value).toLocaleString('ko-KR', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit',
  })
}

onMounted(fetchPosts)
</script>

<template>
  <main class="my-page">
    <header class="topbar">
      <button class="back-button" @click="router.push('/home')">
        <ArrowLeft :size="20" />
      </button>
      <h1>내가 작성한 글</h1>
    </header>

    <section class="page-content">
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
        <button @click="fetchPosts">다시 시도</button>
      </div>

      <div v-else-if="posts.length === 0" class="empty-state">
        <MessageCircle :size="35" />
        <strong>작성한 글이 없습니다.</strong>
      </div>

      <div v-else class="post-list">
        <article v-for="post in posts" :key="post.id" class="post-card">
          <div class="post-main" @click="openPost(post.id)">
            <div class="post-top">
              <span class="topic-badge">{{ post.topic }}</span>
              <span class="post-date">{{ formatDate(post.created_at) }}</span>
            </div>

            <h2>{{ post.title }}</h2>
            <p class="post-preview">{{ post.content }}</p>

            <div class="post-bottom">
              <div class="author">
                <img v-if="post.author_image" :src="post.author_image" alt="" />
                <div v-else class="mini-avatar"><UserRound :size="14" /></div>
                <span>{{ post.author_name || '이름 없음' }}</span>
              </div>

              <div class="post-meta">
                <span><MessageCircle :size="15" />{{ post.comment_count }}</span>
                <ChevronRight :size="17" />
              </div>
            </div>
          </div>

          <div class="post-actions">
            <button type="button" class="edit-button" @click.stop="editPost(post.id)">
              <Pencil :size="15" /> 수정
            </button>
            <button type="button" class="delete-button" @click.stop="openDeletePopup(post)">
              <Trash2 :size="15" /> 삭제
            </button>
          </div>
        </article>
      </div>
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
* { box-sizing: border-box; }
.my-page { min-height: 100vh; background: #f8fafc; color: #172033; }
.topbar { height: 66px; padding: 0 22px; background: white; border-bottom: 1px solid #e8edf3; display: flex; align-items: center; gap: 12px; }
.topbar h1 { font-size: 18px; }
.back-button { width: 38px; height: 38px; border: 0; border-radius: 10px; background: #f1f5f9; display: grid; place-items: center; cursor: pointer; }
.page-content { max-width: 850px; margin: 0 auto; padding: 35px 20px 70px; }
.topic-list { display: flex; gap: 8px; overflow-x: auto; padding: 2px 0 15px; scrollbar-width: none; }
.topic-list::-webkit-scrollbar { display: none; }
.topic-list button { flex-shrink: 0; border: 1px solid #e2e8f0; background: white; color: #64748b; border-radius: 20px; padding: 8px 13px; font-size: 12px; cursor: pointer; }
.topic-list button.active { background: #172033; border-color: #172033; color: white; }
.post-list { display: flex; flex-direction: column; gap: 12px; }
.post-card { position: relative; background: white; border: 1px solid #e8edf3; border-radius: 15px; padding: 18px; display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 14px; transition: border-color .15s, transform .15s; }
.post-card:hover { border-color: #b8c9e3; transform: translateY(-1px); }
.post-main { min-width: 0; cursor: pointer; }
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
.post-meta { gap: 8px; color: #94a3b8; }
.post-meta span { display: flex; align-items: center; gap: 5px; font-size: 12px; }
.post-actions { display: flex; align-items: center; gap: 7px; }
.post-actions button { height: 38px; border: 0; border-radius: 9px; padding: 0 10px; display: flex; align-items: center; gap: 5px; cursor: pointer; font-size: 12px; font-weight: 700; }
.edit-button { background: #eff6ff; color: #2563eb; }
.delete-button { background: #fff1f2; color: #be123c; }
.state-message, .empty-state { text-align: center; padding: 65px 15px; color: #94a3b8; }
.empty-state { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.empty-state strong { color: #475569; }
.state-message button { border: 0; background: #eff6ff; color: #2563eb; padding: 9px 14px; border-radius: 8px; cursor: pointer; }
.error { color: #dc2626; }
.modal-backdrop { position: fixed; z-index: 30; inset: 0; background: rgba(15, 23, 42, .45); display: grid; place-items: center; padding: 20px; }
.delete-modal { position: relative; width: min(420px, 100%); background: white; border-radius: 18px; padding: 28px; text-align: center; box-shadow: 0 20px 55px rgba(15,23,42,.24); }
.modal-close { position: absolute; right: 14px; top: 14px; width: 34px; height: 34px; border: 0; border-radius: 9px; background: #f1f5f9; display: grid; place-items: center; cursor: pointer; }
.modal-icon { color: #dc2626; margin: 4px auto 12px; }
.delete-modal h2 { margin: 0 0 8px; font-size: 18px; }
.delete-modal p { margin: 0; color: #64748b; font-size: 13px; line-height: 1.6; }
.modal-actions { display: flex; gap: 8px; margin-top: 22px; }
.modal-actions button { flex: 1; height: 44px; border: 0; border-radius: 10px; font-weight: 700; cursor: pointer; }
.cancel-button { background: #f1f5f9; color: #475569; }
.confirm-delete-button { background: #dc2626; color: white; }
@media (max-width: 600px) { .page-content { padding: 28px 14px 50px; } .post-card { grid-template-columns: 1fr; } .post-actions { justify-content: flex-end; } }
</style>
