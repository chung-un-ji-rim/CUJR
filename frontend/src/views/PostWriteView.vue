<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter, useRoute, onBeforeRouteLeave } from 'vue-router'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import {
  ArrowLeft,
  Bold,
  Italic,
  Underline,
  Strikethrough,
  Link,
  Image,
  Eye,
  Trash2,
} from 'lucide-vue-next'

const router = useRouter()
const route = useRoute()
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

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
  '생활·라이프',
  '취미·여가',
  '스포츠',
]

const title = ref('')
const content = ref('')
const topic = ref('')
const selectedTopics = ref([])
const sourceInfo = ref('')
const tags = ref([])
const tagInput = ref('')
const previewMode = ref(false)
const imagePanelOpen = ref(false)
const uploadedImages = ref([])
const imageFile = ref(null)
const imageUniqueName = ref('')
const imageUploading = ref(false)
const imageFileInput = ref(null)
const contentInput = ref(null)
const loading = ref(false)
const errorMessage = ref('')
const imageUploadError = ref('')
const deletingImageName = ref('')
const draftKey = ref(route.params.id ? `edit-${route.params.id}` : `draft-${crypto.randomUUID()}`)
const isAdmin = ref(false)
const isNotice = ref(false)
const sensitiveTypes = ref([])
const sensitiveOptions = [
  { value: 'politics', label: '정치' },
  { value: 'sex', label: '성' },
  { value: 'violence', label: '폭력' },
  { value: 'crime', label: '범죄' },
  { value: 'medical', label: '의학' },
]

const isEdit = computed(() => Boolean(route.params.id))

// ── 임시저장 (새 글 작성에서만) ─────────────────────────────
// 화면을 벗어날 때(앱 안 이동, 창 닫기·새로고침) 자동 저장하고,
// 글쓰기 화면을 다시 열면 자동으로 불러온다. 사용자당 임시저장은 1개.
const draftPostId = ref(null) // 불러온 임시저장 글의 id (이미지 목록·업로드에 사용)
const draftNotice = ref('')
let published = false // 게시 성공 후에는 임시저장하지 않음
// 불러오기가 끝나기 전에 나가면 빈 화면이 저장되어 서버가 기존 임시저장을 지워버리므로, 그 전에는 저장하지 않음
let draftReady = false
let lastSavedBody = null // 마지막으로 저장(또는 불러온) 내용: 같으면 다시 보내지 않음

// 이미지가 연결될 글: 수정 화면이면 그 글, 임시저장을 불러왔으면 임시저장 글
const imagePostId = computed(() => (isEdit.value ? route.params.id : draftPostId.value))

function buildDraftBody() {
  return JSON.stringify({
    title: title.value,
    content: content.value,
    topics: selectedTopics.value,
    source_info: sourceInfo.value,
    tags: tags.value,
    is_notice: isNotice.value,
    sensitive_types: sensitiveTypes.value,
    draft_key: draftKey.value,
  })
}

function saveDraft() {
  if (isEdit.value || published || !draftReady) return

  const body = buildDraftBody()
  if (body === lastSavedBody) return
  lastSavedBody = body

  // keepalive: 창이 닫혀도 요청이 끝까지 전송된다 (본문 64KB 제한이 있어 넘으면 일반 요청).
  // text/plain: 다른 포트(5000)로 보내도 CORS 사전요청이 생기지 않게 한다. 서버는 JSON으로 읽는다.
  fetch(`${API_URL}/api/posts/temporary`, {
    method: 'POST',
    credentials: 'include',
    keepalive: new Blob([body]).size <= 60000,
    headers: { 'Content-Type': 'text/plain;charset=UTF-8' },
    body,
  })
    .then((response) => {
      if (!response.ok) lastSavedBody = null
    })
    .catch(() => {
      lastSavedBody = null
    })
}

// 반환값: 서버 응답을 정상적으로 받았는지 (임시저장이 없어도 true)
async function loadTemporaryPost() {
  try {
    const response = await fetch(`${API_URL}/api/posts/temporary`, { credentials: 'include' })
    if (!response.ok) return false
    const { temporary } = await response.json()
    if (!temporary) return true

    title.value = temporary.title || ''
    content.value = temporary.content || ''
    selectedTopics.value = temporary.topics || []
    topic.value = selectedTopics.value[0] || ''
    sourceInfo.value = temporary.source_info || ''
    tags.value = temporary.tags || []
    isNotice.value = Boolean(temporary.is_notice)
    sensitiveTypes.value = temporary.sensitive_types || []
    draftPostId.value = temporary.id
    draftNotice.value = `임시저장된 글을 불러왔습니다. (${new Date(temporary.updated_at).toLocaleString()})`
    return true
  } catch {
    // 임시저장을 못 불러와도 글쓰기는 가능해야 하므로 조용히 넘어감
    return false
  }
}

onBeforeRouteLeave(() => {
  saveDraft()
})

function handlePageHide() {
  saveDraft()
}

function toggleTopic(selectedTopic, checked) {
  if (checked) {
    if (selectedTopics.value.length >= 3) return
    selectedTopics.value = [...selectedTopics.value, selectedTopic]
  } else {
    selectedTopics.value = selectedTopics.value.filter((item) => item !== selectedTopic)
  }
  topic.value = selectedTopics.value[0] || ''
}

async function loadPost() {
  try {
    const meResponse = await fetch(`${API_URL}/api/me`, { credentials: 'include' })
    if (meResponse.ok) {
      const me = await meResponse.json()
      isAdmin.value = Boolean(me.is_admin)
    }
  } catch {
    isAdmin.value = false
  }

  if (!isEdit.value) {
    // 불러오기에 실패하면 자동저장을 켜지 않음: 보이지 않는 기존 임시저장을 덮어쓰지 않기 위해
    if (await loadTemporaryPost()) {
      // 불러온 상태(또는 빈 화면)를 기준으로 삼아, 아무것도 안 바꾸고 나가면 저장 요청을 보내지 않음
      lastSavedBody = buildDraftBody()
      draftReady = true
    }
    return
  }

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
    selectedTopics.value = data.post.topics || [data.post.topic]
    sourceInfo.value = data.post.source_info || ''
    tags.value = data.post.tags || []
    isNotice.value = Boolean(data.post.is_notice)
    sensitiveTypes.value = data.post.sensitive_types || []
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
  if (!selectedTopics.value.length) selectedTopics.value = [topic.value]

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
        topics: selectedTopics.value,
        source_info: sourceInfo.value,
        tags: tags.value,
        is_notice: isNotice.value,
        sensitive_types: sensitiveTypes.value,
        draft_key: draftKey.value,
      }),
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.error || '게시글 저장에 실패했습니다.')
    }

    const postId = isEdit.value ? route.params.id : data.id
    published = true // 서버가 임시저장을 이 글로 전환했으므로, 화면을 벗어날 때 다시 저장하지 않음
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

const renderedContent = computed(() => {
  if (!content.value) return ''

  marked.setOptions({ breaks: true, gfm: true })
  const resolvedContent = content.value.replace(
    /!\[([^\]]*)\]\(([A-Za-z0-9_-]+)\)/g,
    (_match, description, uniqueName) => `![${description}](${API_URL}/api/post-images/${uniqueName})`
  )
  return DOMPurify.sanitize(marked.parse(resolvedContent), {
    ADD_TAGS: ['u'],
  })
})

function wrapSelection(before, after = before, placeholder = '텍스트') {
  const textarea = contentInput.value
  if (!textarea) return

  const start = textarea.selectionStart
  const end = textarea.selectionEnd
  const selected = content.value.slice(start, end) || placeholder
  const replacement = `${before}${selected}${after}`

  content.value = content.value.slice(0, start) + replacement + content.value.slice(end)

  requestAnimationFrame(() => {
    textarea.focus()
    textarea.setSelectionRange(start + before.length, start + before.length + selected.length)
  })
}

function toggleImagePanel() {
  imagePanelOpen.value = !imagePanelOpen.value
  if (imagePanelOpen.value) {
    loadUploadedImages()
  }
}

async function loadUploadedImages() {
  try {
    const query = imagePostId.value
      ? `post_id=${encodeURIComponent(imagePostId.value)}`
      : `draft_key=${encodeURIComponent(draftKey.value)}`
    const response = await fetch(`${API_URL}/api/post-images?${query}`, { credentials: 'include' })
    const data = await response.json()
    if (response.ok) uploadedImages.value = data.images || []
  } catch {
    uploadedImages.value = []
  }
}

function handleImageFile(event) {
  imageFile.value = event.target.files?.[0] || null
}

async function uploadPostImage() {
  imageUploadError.value = ''

  if (!imageFile.value) {
    imageUploadError.value = '업로드할 이미지를 선택해주세요.'
    return
  }

  if (!/^[A-Za-z0-9_-]{1,80}$/.test(imageUniqueName.value.trim())) {
    imageUploadError.value = '고유 이름은 영문, 숫자, -, _만 사용하고 80자 이하로 입력해주세요.'
    return
  }

  imageUploading.value = true

  try {
    const formData = new FormData()
    formData.append('image', imageFile.value)
    formData.append('unique_name', imageUniqueName.value.trim())
    formData.append('draft_key', draftKey.value)
    if (imagePostId.value) formData.append('post_id', String(imagePostId.value))

    const response = await fetch(`${API_URL}/api/post-images`, {
      method: 'POST', credentials: 'include', body: formData,
    })
    const data = await response.json()

    if (!response.ok) throw new Error(data.error || '이미지 업로드에 실패했습니다.')

    imageUniqueName.value = ''
    imageFile.value = null
    if (imageFileInput.value) imageFileInput.value.value = ''
    await loadUploadedImages()
  } catch (error) {
    imageUploadError.value = error.message
  } finally {
    imageUploading.value = false
  }
}

function insertUploadedImage(uniqueName) {
  const textarea = contentInput.value
  if (!textarea) {
    content.value += `\n![이미지 설명](${uniqueName})\n`
    return
  }

  const start = textarea.selectionStart
  const end = textarea.selectionEnd
  const replacement = `\n![이미지 설명](${uniqueName})\n`
  content.value = content.value.slice(0, start) + replacement + content.value.slice(end)

  requestAnimationFrame(() => {
    textarea.focus()
    textarea.setSelectionRange(start + replacement.length, start + replacement.length)
  })
}

async function deleteUploadedImage(uniqueName) {
  if (!confirm('업로드한 이미지를 삭제할까요?')) return

  deletingImageName.value = uniqueName
  try {
    const response = await fetch(`${API_URL}/api/post-images/${encodeURIComponent(uniqueName)}`, {
      method: 'DELETE', credentials: 'include',
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '이미지 삭제에 실패했습니다.')
    await loadUploadedImages()
  } catch (error) {
    imageUploadError.value = error.message
  } finally {
    deletingImageName.value = ''
  }
}

onMounted(() => {
  window.addEventListener('pagehide', handlePageHide)
  loadPost()
})

onBeforeUnmount(() => {
  window.removeEventListener('pagehide', handlePageHide)
})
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
      <p v-if="draftNotice" class="draft-notice">{{ draftNotice }}</p>

      <label for="topic">대분야 (최대 3개, 첫 선택이 우선 분야)</label>
      <div v-if="selectedTopics.length" class="selected-topic-stack" aria-label="selected topics in order">
        <span v-for="(item, index) in selectedTopics" :key="`top-${item}`" class="selected-topic-chip">
          <b>{{ index + 1 }}</b>{{ item }}
        </span>
      </div>
      <div class="topic-options">
        <option value="" disabled>주제를 선택해주세요</option>
        <label v-for="item in topics" :key="item">
          <input
            type="checkbox"
            :checked="selectedTopics.includes(item)"
            :disabled="selectedTopics.length >= 3 && !selectedTopics.includes(item)"
            @change="toggleTopic(item, $event.target.checked)"
          />
          {{ item }}
        </label>
      </div>
      <div v-if="false" class="selected-topic-stack">
        <span v-for="(item, index) in selectedTopics" :key="item" class="selected-topic-chip">
          <b>{{ index + 1 }}</b>{{ item }}
        </span>
      </div>

      <label for="title">제목</label>
      <input id="title" v-model="title" maxlength="100" placeholder="제목을 입력해주세요" />

      <label for="content">내용</label>

      <div class="markdown-toolbar">
        <button type="button" title="굵게" aria-label="굵게" @click="wrapSelection('**', '**', '굵은 텍스트')">
          <Bold :size="17" />
        </button>
        <button type="button" title="이탤릭" aria-label="이탤릭" @click="wrapSelection('*', '*', '이탤릭 텍스트')">
          <Italic :size="17" />
        </button>
        <button type="button" title="밑줄" aria-label="밑줄" @click="wrapSelection('<u>', '</u>', '밑줄 텍스트')">
          <Underline :size="17" />
        </button>
        <button type="button" title="취소선" aria-label="취소선" @click="wrapSelection('~~', '~~', '취소선 텍스트')">
          <Strikethrough :size="17" />
        </button>
        <button type="button" title="링크" aria-label="링크" @click="insertLink">
          <Link :size="17" />
        </button>
        <button
          type="button"
          :class="['image-panel-button', { active: imagePanelOpen }]"
          :title="imagePanelOpen ? '이미지 추가 숨기기' : '이미지 추가'"
          :aria-label="imagePanelOpen ? '이미지 추가 숨기기' : '이미지 추가'"
          @click="toggleImagePanel"
        >
          <Image :size="17" />
          {{ imagePanelOpen ? '숨기기' : '이미지 추가' }}
        </button>
        <button
          type="button"
          class="preview-button"
          :class="{ active: previewMode }"
          @click="previewMode = !previewMode"
        >
          <Eye :size="17" />
          {{ previewMode ? '편집' : '미리보기' }}
        </button>
      </div>

      <section v-if="imagePanelOpen" class="image-upload-panel">
        <div class="image-upload-fields">
          <label class="image-file-field">
            <span class="file-button"><Image :size="16" /> 이미지 파일 선택</span>
            <span class="file-name">{{ imageFile ? imageFile.name : '선택된 파일 없음' }}</span>
            <input
              ref="imageFileInput"
              type="file"
              accept="image/png,image/jpeg,image/webp,image/gif"
              @change="handleImageFile"
            />
          </label>

          <input
            v-model="imageUniqueName"
            maxlength="80"
            placeholder="이미지 고유 이름 (예: diagram-1)"
          />

          <div class="image-upload-action">
            <button
              type="button"
              class="image-upload-button"
              :disabled="imageUploading"
              @click="uploadPostImage"
            >
              {{ imageUploading ? '업로드 중...' : '업로드' }}
            </button>
            <p v-if="imageUploadError" class="image-upload-error">
              {{ imageUploadError }}
            </p>
          </div>
        </div>

        <div v-if="uploadedImages.length" class="uploaded-image-table">
          <div class="uploaded-image-header">
            <span>이미지</span>
            <span>고유 이름</span>
            <span>삭제</span>
          </div>

          <div
            v-for="image in uploadedImages"
            :key="image.unique_name"
            class="uploaded-image-row"
            role="button"
            tabindex="0"
            title="클릭하면 본문에 이미지가 삽입됩니다"
            @click="insertUploadedImage(image.unique_name)"
            @keydown.enter="insertUploadedImage(image.unique_name)"
            @keydown.space.prevent="insertUploadedImage(image.unique_name)"
          >
            <img :src="`${API_URL}/api/post-images/${image.unique_name}`" alt="" />
            <strong>{{ image.unique_name }}</strong>
            <button
              type="button"
              class="delete-image-button"
              :disabled="deletingImageName === image.unique_name"
              @click.stop="deleteUploadedImage(image.unique_name)"
            >
              <Trash2 :size="15" />
              {{ deletingImageName === image.unique_name ? '삭제 중' : '삭제' }}
            </button>
          </div>
        </div>
      </section>

      <textarea
        v-if="!previewMode"
        id="content"
        ref="contentInput"
        v-model="content"
        maxlength="20000"
        placeholder="내용을 Markdown 문법으로 입력해주세요."
      ></textarea>

      <div v-else class="markdown-preview">
        <div v-if="content" class="rendered-markdown" v-html="renderedContent"></div>
        <p v-else class="preview-empty">아직 작성한 내용이 없습니다.</p>
      </div>

      <label for="source-info">출처 정보</label>
      <textarea
        id="source-info"
        v-model="sourceInfo"
        maxlength="5000"
        placeholder="본문과 구분되는 출처 정보를 입력해주세요."
        class="source-input"
      ></textarea>

      <label for="tag-input">자유 태그 <span class="tag-count">{{ tags.length }}/10</span></label>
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

      <label v-if="isAdmin" class="notice-checkbox">
        <input v-model="isNotice" type="checkbox" />
        <span>이 글을 공지로 등록</span>
      </label>

      <div class="sensitive-section">
        <div class="sensitive-title">민감 콘텐츠 유형 <span>(복수 선택 가능)</span></div>
        <fieldset class="sensitive-fieldset" aria-label="민감 콘텐츠 유형">
        <label v-for="option in sensitiveOptions" :key="option.value" class="sensitive-option">
          <input v-model="sensitiveTypes" type="checkbox" :value="option.value" />
          <span>{{ option.label }}</span>
        </label>
          <small>선택하면 게시글에 민감 콘텐츠 표시가 추가됩니다.</small>
        </fieldset>
      </div>

      <button class="submit-button" :disabled="loading" @click="submitPost">
        {{ loading ? '저장 중...' : isEdit ? '수정 완료' : '게시글 작성' }}
      </button>

      <p v-if="errorMessage" class="error">
        {{ errorMessage }}
      </p>
    </section>
  </main>
</template>

<style scoped>
* {
  box-sizing: border-box;
}

.write-page {
  min-height: 100vh;
  background: var(--color-bg);
  color: var(--color-text);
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
  background: var(--color-surface);
  display: grid;
  place-items: center;
  cursor: pointer;
}

.form {
  max-width: 760px;
  margin: 25px auto;
  padding: 25px;
  border-radius: 16px;
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  display: flex;
  flex-direction: column;
  gap: 11px;
}

.form label {
  margin-top: 12px;
  font-size: 13px;
  font-weight: 700;
  color: var(--color-text-secondary);
}

.form input,
.form select,
.form textarea {
  width: 100%;
  border: 1px solid var(--color-border-strong);
  border-radius: 10px;
  padding: 12px;
  font: inherit;
  font-size: 14px;
  outline: none;
  background: var(--color-surface);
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
  border-color: var(--color-primary);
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
  background: var(--color-primary-soft);
  color: var(--color-link);
  font-weight: 700;
  cursor: pointer;
}

.tag-count {
  float: right;
  color: var(--color-text-subtle);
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
  background: var(--color-divider);
  color: var(--color-text-secondary);
  padding: 7px 10px;
  cursor: pointer;
  font-size: 12px;
}

.tag-chip:hover {
  border-color: var(--color-tag);
}

.submit-button {
  height: 48px;
  margin-top: 15px;
  border: 0;
  border-radius: 10px;
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-weight: 700;
  cursor: pointer;
}

.submit-button:disabled {
  opacity: 0.6;
}

.error {
  color: var(--color-danger);
  font-size: 13px;
}

.draft-notice {
  margin: 0;
  padding: 10px 12px;
  border: 1px solid var(--color-primary-soft-border);
  border-radius: 8px;
  background: var(--color-primary-soft);
  color: var(--color-link);
  font-size: 13px;
}

.editor-container {
  position: relative;
}

.toolbar {
  position: absolute;
  top: -8px;
  left: 0;
  right: 0;
  display: flex;
  gap: 4px;
}

.preview {
  margin-top: 8px;
  padding: 12px;
  border: 1px solid var(--color-border-strong);
  border-radius: 10px;
  background: var(--color-surface-muted);
}

.markdown-toolbar {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  padding: 8px;
  border: 1px solid var(--color-border-strong);
  border-bottom: 0;
  border-radius: 10px 10px 0 0;
  background: var(--color-bg);
}

.markdown-toolbar + textarea,
.markdown-toolbar + .markdown-preview {
  border-radius: 0 0 10px 10px;
}

.markdown-toolbar button {
  height: 34px;
  min-width: 34px;
  border: 0;
  border-radius: 8px;
  background: var(--color-surface);
  color: var(--color-text-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.markdown-toolbar button:hover,
.markdown-toolbar button.active {
  background: var(--color-accent-soft);
  color: var(--color-link);
}

.markdown-toolbar .image-panel-button {
  width: 98px;
  flex: 0 0 98px;
  justify-content: center;
  white-space: nowrap;
}

.markdown-toolbar .preview-button {
  margin-left: auto;
}

.markdown-preview {
  min-height: 300px;
  border: 1px solid var(--color-border-strong);
  padding: 14px;
  background: var(--color-surface);
  line-height: 1.7;
}

.preview-empty {
  color: var(--color-text-subtle);
  font-size: 13px;
}

.rendered-markdown {
  overflow-wrap: anywhere;
}

.rendered-markdown img {
  display: block;
  width: auto;
  max-width: min(100%, 720px);
  height: auto;
  margin: 12px auto;
  border-radius: 10px;
}

.rendered-markdown a {
  color: var(--color-link);
}

.image-upload-panel {
  margin-top: 0;
  border-top: 0;
}

.image-file-field {
  height: 40px;
  min-width: 0;
  border: 1px solid var(--color-border-strong);
  border-radius: 8px;
  background: var(--color-surface);
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 8px;
  overflow: hidden;
}

.image-file-field input {
  display: none;
}

.file-button {
  height: 28px;
  border: 0;
  border-radius: 6px;
  background: var(--color-primary-soft);
  color: var(--color-link);
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 0 8px;
  white-space: nowrap;
  font-size: 12px;
  cursor: pointer;
}

.file-name {
  min-width: 0;
  color: var(--color-text-muted);
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.image-upload-fields > input {
  width: 100%;
  border: 1px solid var(--color-border-strong);
  border-radius: 8px;
  padding: 0 10px;
  background: var(--color-surface);
  font: inherit;
  font-size: 13px;
  color: var(--color-text);
  outline: none;
}

.image-upload-fields > input:focus {
  border-color: var(--color-primary);
}

.image-upload-fields {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(120px, 1fr) 120px;
  align-items: start;
  gap: 8px;
}

.image-upload-action {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 6px;
}

.image-upload-button {
  width: 120px;
  height: 40px;
  border: 0;
  border-radius: 10px;
  background: var(--color-primary);
  color: var(--color-on-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font: inherit;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}

.image-upload-button:hover {
  background: var(--color-primary-hover);
}

.image-upload-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.image-upload-error {
  margin: 0;
  max-width: 220px;
  color: var(--color-danger);
  font-size: 12px;
  line-height: 1.4;
}

.uploaded-image-table {
  width: 100%;
  margin-top: 12px;
  border-collapse: collapse;
}

.uploaded-image-header {
  display: grid;
  grid-template-columns: 96px minmax(120px, 1fr) 92px;
  align-items: center;
  gap: 12px;
  box-sizing: border-box;
  font-size: 12px;
  background: var(--color-surface-muted);
  font-weight: 700;
  color: var(--color-text);
  text-align: left;
  padding: 10px;
  border-radius: 8px 8px 0 0;
}

.uploaded-image-header span:nth-child(n+3) {
  text-align: center;
}

.uploaded-image-row {
  display: grid;
  grid-template-columns: 96px minmax(120px, 1fr) 92px;
  gap: 12px;
  box-sizing: border-box;
  padding: 10px;
  border-bottom: 1px solid var(--color-border);
  align-items: center;
  cursor: pointer;
  transition: background 0.15s ease;
}

.uploaded-image-row:hover {
  background: var(--color-bg);
}

.uploaded-image-row:focus-visible {
  outline: 2px solid var(--color-primary-soft-border);
  outline-offset: -2px;
}

.uploaded-image-row strong,
.uploaded-image-row img,
.uploaded-image-row button {
  align-self: center;
}

.delete-image-button {
  width: 92px;
  height: 36px;
  border: 0;
  border-radius: 10px;
  background: var(--color-danger-soft);
  color: var(--color-danger);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  font: inherit;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}

.delete-image-button:hover {
  background: var(--color-danger-soft);
}

.delete-image-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.notice-checkbox {
  height: 44px;
  border: 1px solid var(--color-primary-soft-border);
  border-radius: 10px;
  background: var(--color-primary-soft);
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 12px;
  color: var(--color-link);
  font-size: 13px;
  cursor: pointer;
}

.sensitive-title {
  font: inherit;
  font-size: 13px;
  font-weight: 700;
  white-space: nowrap;
}

.topic-options {
  width: 100%;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 8px;
  margin-top: 8px;
  padding: 12px;
  border: 1px solid var(--color-border);
  border-radius: 12px;
  background: var(--color-bg);
  overflow: visible;
}

.topic-options > option {
  display: none;
}

.topic-options label {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
  padding: 8px 9px;
  border: 1px solid var(--color-border);
  border-radius: 9px;
  background: var(--color-surface);
  color: var(--color-text-secondary);
  font-size: 12px;
  cursor: pointer;
}

.topic-options input {
  width: 14px;
  height: 14px;
  flex: 0 0 14px;
  margin: 0;
  accent-color: var(--color-primary);
}

.selected-topic-stack {
  display: flex;
  gap: 7px;
  overflow-x: auto;
  margin-top: 10px;
  padding: 2px 0 5px;
}

.selected-topic-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex: 0 0 auto;
  padding: 7px 10px 7px 7px;
  border-radius: 999px;
  background: var(--color-primary-hover);
  color: var(--color-on-primary);
  font-size: 12px;
  box-shadow: 0 3px 8px var(--color-focus-ring);
}

.selected-topic-chip b {
  display: grid;
  width: 18px;
  height: 18px;
  place-items: center;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  font-size: 10px;
}

.sensitive-title span {
  font-weight: 400;
}

.sensitive-fieldset {
  margin: 6px 0 0;
  padding: 14px;
  border: 1px solid var(--color-warning-soft-border);
  border-radius: 12px;
  background: var(--color-warning-soft);
}

.sensitive-option {
  display: inline-flex;
  gap: 6px;
  margin: 8px 18px 0 0;
  font: inherit;
  font-size: 13px;
  white-space: nowrap;
}

.sensitive-option input {
  width: 16px;
  height: 16px;
  margin: 0;
  accent-color: var(--color-primary);
}

.sensitive-fieldset small {
  display: block;
  margin-top: 10px;
  color: var(--color-warning);
}

.notice-checkbox input {
  width: 16px;
  height: 16px;
  accent-color: var(--color-primary);
}

@media (max-width: 600px) {
  .topic-options {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .topic-options label {
    overflow: hidden;
    overflow-wrap: anywhere;
  }

  .image-upload-fields {
    grid-template-columns: 1fr;
  }

  .image-upload-action,
  .image-upload-button,
  .image-upload-error {
    width: 100%;
  }

  .image-upload-button {
    height: 42px;
  }

  .uploaded-image-header {
    display: none;
  }

  .uploaded-image-row {
    grid-template-columns: 72px minmax(0, 1fr) 92px;
    gap: 8px;
  }

  .uploaded-image-row img {
    width: 72px;
    height: 72px;
  }

  .rendered-markdown img {
    width: 100%;
    max-width: 100%;
  }
}
</style>
