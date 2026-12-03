<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ArrowLeft } from 'lucide-vue-next'

const router = useRouter()
const route = useRoute()
const API_URL = 'http://localhost:5000'

const topics = [
  '철학·사상',
  '역사·문명',
  '언어·문학',
  '사회',
  '정치·법',
  '경제·경영',
  '수학·논리',
  '자연과학',
  '생명·의학',
  '기술·공학',
  '예술·창작',
  '생활·라이프스타일',
  '취미·여가',
  '스포츠',
]

const title = ref('')
const content = ref('')
const topic = ref('')
const sourceInfo = ref('')
const tags = ref([])
const tagInput = ref('')
const loading = ref(false)
const errorMessage = ref('')

const isEdit = computed(() => Boolean(route.params.id))

async function loadPost() {
  if (!isEdit.value) return

  loading.value = true

  try {
    const response = await fetch(`${API_URL}/api/posts/${route.params.id}`, {
      credentials: 'include',
    })

    if (!response.ok) {
      throw new Error('게시글을 불러오지 못했습니다.')
    }

    const data = await response.json()

    title.value = data.post.title
    content.value = data.post.content
    topic.value = data.post.topic
    sourceInfo.value = data.post.source_info || ''
    tags.value = data.post.tags || []
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
  }
}

async function submitPost() {
  errorMessage.value = ''

  if (!title.value.trim()) {
    errorMessage.value = '제목을 입력해주세요.'
    return
  }

  if (!content.value.trim()) {
    errorMessage.value = '내용을 입력해주세요.'
    return
  }

  if (!topic.value) {
    errorMessage.value = '주제를 선택해주세요.'
    return
  }

  loading.value = true

  try {
    const url = isEdit.value ? `${API_URL}/api/posts/${route.params.id}` : `${API_URL}/api/posts`

    const response = await fetch(url, {
      method: isEdit.value ? 'PUT' : 'POST',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        title: title.value,
        content: content.value,
        topic: topic.value,
        source_info: sourceInfo.value,
        tags: tags.value,
      }),
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.error || '게시글 저장에 실패했습니다.')
    }

    const postId = isEdit.value ? route.params.id : data.id
    router.replace(`/post/${postId}`)
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
  }
}

function addTag() {
  const tag = tagInput.value.trim().replace(/^#/, '').slice(0, 30)
  if (!tag) return

  if (tags.value.length >= 10) {
    errorMessage.value = '태그는 최대 10개까지 입력할 수 있습니다.'
    return
  }

  if (!tags.value.includes(tag)) {
    tags.value.push(tag)
  }
  tagInput.value = ''
  errorMessage.value = ''
}

function removeTag(tag) {
  tags.value = tags.value.filter((item) => item !== tag)
}

onMounted(loadPost)
</script>

<template>
  <main class="write-page">
    <header class="topbar">
      <button class="back-button" @click="router.back()">
        <ArrowLeft :size="20" />
      </button>
      <h1>{{ isEdit ? '게시글 수정' : '새 게시글' }}</h1>
    </header>

    <section class="form">
      <label for="topic">주제</label>
      <select id="topic" v-model="topic">
        <option value="" disabled>주제를 선택해주세요</option>
        <option v-for="item in topics" :key="item" :value="item">
          {{ item }}
        </option>
      </select>

      <label for="title">제목</label>
      <input id="title" v-model="title" maxlength="100" placeholder="제목을 입력해주세요" />

      <label for="content">내용</label>
      <textarea
        id="content"
        v-model="content"
        maxlength="20000"
        placeholder="내용을 입력해주세요."
      ></textarea>

      <label for="source-info">출처 정보</label>
      <textarea
        id="source-info"
        v-model="sourceInfo"
        maxlength="5000"
        placeholder="본문과 구분되는 출처 정보를 입력해주세요."
        class="source-input"
      ></textarea>

      <label for="tag-input"
        >자유 태그 <span class="tag-count">{{ tags.length }}/10</span></label
      >
      <div class="tag-input-row">
        <input
          id="tag-input"
          v-model="tagInput"
          maxlength="30"
          placeholder="태그를 입력하고 Enter를 누르세요"
          @keydown.enter.prevent="addTag"
        />
        <button type="button" class="tag-add-button" @click="addTag">추가</button>
      </div>
      <div v-if="tags.length" class="tag-list">
        <button
          v-for="tag in tags"
          :key="tag"
          type="button"
          class="tag-chip"
          @click="removeTag(tag)"
        >
          #{{ tag }} ×
        </button>
      </div>

      <p v-if="errorMessage" class="error">
        {{ errorMessage }}
      </p>

      <button class="submit-button" :disabled="loading" @click="submitPost">
        {{ loading ? '저장 중...' : isEdit ? '수정 완료' : '게시글 작성' }}
      </button>
    </section>
  </main>
</template>

<style scoped>
* {
  box-sizing: border-box;
}

.write-page {
  min-height: 100vh;
  background: #f8fafc;
  color: #172033;
  padding: 0 18px 50px;
}

.topbar {
  max-width: 760px;
  height: 65px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  gap: 13px;
}

.topbar h1 {
  font-size: 18px;
}

.back-button {
  width: 37px;
  height: 37px;
  border: 0;
  border-radius: 10px;
  background: white;
  display: grid;
  place-items: center;
  cursor: pointer;
}

.form {
  max-width: 760px;
  margin: 25px auto;
  padding: 25px;
  border-radius: 16px;
  border: 1px solid #e8edf3;
  background: white;
  display: flex;
  flex-direction: column;
  gap: 11px;
}

.form label {
  margin-top: 12px;
  font-size: 13px;
  font-weight: 700;
  color: #475569;
}

.form input,
.form select,
.form textarea {
  width: 100%;
  border: 1px solid #dce3ec;
  border-radius: 10px;
  padding: 12px;
  font: inherit;
  font-size: 14px;
  outline: none;
  background: white;
}

.form input,
.form select {
  height: 46px;
}

.form textarea {
  min-height: 300px;
  resize: vertical;
  line-height: 1.7;
}

.form textarea.source-input {
  min-height: 120px !important;
}

.form input:focus,
.form select:focus,
.form textarea:focus {
  border-color: #3b82f6;
}

.tag-input-row {
  display: flex;
  gap: 8px;
}

.tag-add-button {
  width: 68px;
  height: 46px;
  border: 0;
  border-radius: 10px;
  background: #eff6ff;
  color: #2563eb;
  font-weight: 700;
  cursor: pointer;
}

.tag-count {
  float: right;
  color: #94a3b8;
  font-weight: 500;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.tag-chip {
  border: 0;
  border-radius: 999px;
  background: #edf2f7;
  color: #475569;
  padding: 7px 10px;
  cursor: pointer;
  font-size: 12px;
}

.tag-chip:hover {
  border-color: #01579b;
}

.submit-button {
  height: 48px;
  margin-top: 15px;
  border: 0;
  border-radius: 10px;
  background: #2563eb;
  color: white;
  font-weight: 700;
  cursor: pointer;
}

.submit-button:disabled {
  opacity: 0.6;
}

.error {
  color: #dc2626;
  font-size: 13px;
}

@media (max-width: 480px) {
  .form {
    padding: 18px;
  }

  .form textarea {
    min-height: 260px;
  }
}
</style>
