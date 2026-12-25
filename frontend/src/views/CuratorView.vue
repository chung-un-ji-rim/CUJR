<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import PostTypeLabel from '../components/PostTypeLabel.vue'
import { allTopics } from '../topics'
import { ArrowLeft, Shield, Trash2, CheckCircle } from 'lucide-vue-next'
import { API_URL } from '../config'
import { clearPostLists } from '../postListCache'

const router = useRouter()
const posts = ref([])
const comments = ref([])
const appendages = ref([])
const loading = ref(true)
const errorMessage = ref('')

async function loadPosts() {
  loading.value = true
  errorMessage.value = ''

  try {
    const response = await fetch(`${API_URL}/api/curator/reports`, { credentials: 'include' })

    if (response.status === 403) {
      router.replace('/home')
      return
    }

    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '신고 목록을 불러오지 못했습니다.')
    posts.value = data.posts
    comments.value = data.comments || []
    appendages.value = data.appendages || []
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
  }
}

async function clearReport(postId) {
  try {
    const response = await fetch(`${API_URL}/api/curator/posts/${postId}/clear`, {
      method: 'POST',
      credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '신고 해제에 실패했습니다.')
    clearPostLists()
    await loadPosts()
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function vote(postId, valid) {
  const response = await fetch(`${API_URL}/api/curator/posts/${postId}/vote`, {
    method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ valid }),
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || '신고 처리에 실패했습니다.')
  clearPostLists()
  await loadPosts()
}

async function voteTarget(kind, id, valid) {
  const response = await fetch(`${API_URL}/api/curator/${kind}/${id}/vote`, {
    method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ valid }),
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || '신고 처리에 실패했습니다.')
  clearPostLists()
  await loadPosts()
}

function voteComment(id, valid) { return voteTarget('comments', id, valid).catch((error) => { errorMessage.value = error.message }) }
function voteAppendage(id, valid) { return voteTarget('appendages', id, valid).catch((error) => { errorMessage.value = error.message }) }

async function forceDelete(postId) {
  if (!confirm('이 게시글을 강제 삭제할까요?')) return

  try {
    const response = await fetch(`${API_URL}/api/curator/posts/${postId}`, {
      method: 'DELETE',
      credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '게시글 삭제에 실패했습니다.')
    clearPostLists()
    await loadPosts()
  } catch (error) {
    errorMessage.value = error.message
  }
}

onMounted(loadPosts)
</script>

<template>
  <main class="curator-page">
    <header class="topbar">
      <button class="back-button" @click="router.push('/home')">
        <ArrowLeft :size="20" />
      </button>
      <Shield :size="20" />
      <h1>큐레이터 심사</h1>
    </header>

    <section class="content">
      <p v-if="errorMessage" class="error-message">{{ errorMessage }}</p>
      <p v-if="loading" class="state">신고 목록을 불러오는 중...</p>
      <p v-else-if="posts.length === 0" class="state">심사할 신고 게시글이 없습니다.</p>

      <article v-for="post in posts" :key="post.id" class="report-card">
        <div>
          <span class="topic">{{ allTopics(post).join(' · ') }}</span>
          <h2><PostTypeLabel :type="post.post_type" />{{ post.title }}</h2>
          <p>{{ post.author_name }} · 신고 {{ post.report_count }}회</p>
        </div>

        <div class="actions">
          <button class="clear" @click="vote(post.id, true)">
            <CheckCircle :size="16" /> 유효 신고
          </button>
          <button class="clear" @click="vote(post.id, false)">비유효 신고</button>
          <button class="clear" @click="clearReport(post.id)">
            <CheckCircle :size="16" /> 신고 해제
          </button>
          <button class="delete" @click="forceDelete(post.id)">
            <Trash2 :size="16" /> 강제 삭제
          </button>
        </div>
      </article>

      <article v-for="comment in comments" :key="`comment-${comment.id}`" class="report-card">
        <div><span class="topic">댓글 신고</span><h2>{{ comment.content }}</h2><p>{{ comment.author_name }} · 신고 {{ comment.report_count }}회</p></div>
        <div class="actions"><button class="clear" @click="voteComment(comment.id, true)">유효 신고</button><button class="clear" @click="voteComment(comment.id, false)">비유효 신고</button></div>
      </article>
      <article v-for="response in appendages" :key="`response-${response.id}`" class="report-card">
        <div><span class="topic">리스폰스 신고</span><h2>{{ response.content }}</h2><p>{{ response.author_name }} · 신고 {{ response.report_count }}회</p></div>
        <div class="actions"><button class="clear" @click="voteAppendage(response.id, true)">유효 신고</button><button class="clear" @click="voteAppendage(response.id, false)">비유효 신고</button></div>
      </article>
    </section>
  </main>
</template>

<style scoped>
.curator-page {
  min-height: 100dvh;
  background: transparent;
  color: var(--color-text);
}
.topbar {
  height: 64px;
  display: flex;
  align-items: center;
  gap: 10px;
  max-width: 760px;
  margin: auto;
  padding: 0 18px;
}
.topbar h1 {
  font-size: 18px;
}
.back-button {
  width: 38px;
  height: 38px;
  border: 0;
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-surface);
  display: grid;
  place-items: center;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}
.content {
  max-width: 760px;
  margin: 20px auto;
  padding: 0 18px 40px;
}
.report-card {
  background: var(--color-surface);
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(14px * var(--radius-scale));
  box-shadow: var(--shadow-surface);
  padding: 18px;
  margin-bottom: 12px;
  display: flex;
  justify-content: space-between;
  gap: 16px;
  border-image: var(--frame);
  background-image: var(--surface-image);
}
.topic {
  color: var(--color-link);
  font-size: 12px;
}
.report-card h2 {
  font-size: 16px;
  margin: 8px 0 5px;
}
.report-card p {
  color: var(--color-text-muted);
  font-size: 12px;
}
.actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.actions button {
  height: 38px;
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 10px;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}
.clear {
  background: var(--color-success-soft);
  color: var(--color-success);
}
.delete {
  background: var(--color-danger-soft);
  color: var(--color-danger);
}
.state,
.error-message {
  text-align: center;
  padding: 40px 0;
  color: var(--color-text-muted);
}
.error-message {
  color: var(--color-danger);
}
@media (max-width: 600px) {
  .report-card {
    flex-direction: column;
  }
  .actions {
    justify-content: flex-end;
  }
}
</style>
