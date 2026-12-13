<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Camera, Trash2, Save, User } from 'lucide-vue-next'

const router = useRouter()
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

const name = ref('')
const email = ref('')
const profileImage = ref('')
const joinedAt = ref('')
const memberStatus = ref('active')
const hiddenSensitiveTypes = ref([])
const sensitiveOptions = [
  { value: 'politics', label: '정치' },
  { value: 'sex', label: '성' },
  { value: 'violence', label: '폭력' },
  { value: 'crime', label: '범죄' },
  { value: 'medical', label: '의학' },
]
const loading = ref(true)
const saving = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const fileInput = ref(null)

function formatMemberStatus(status) {
  const labels = {
    adapting: '적응 중',
    active: '활동 중',
    dormant: '휴면',
    exited: '탈퇴',
  }

  return labels[status] || '활동 중'
}

async function loadProfile() {
  loading.value = true
  errorMessage.value = ''

  try {
    const response = await fetch(`${API_URL}/api/me`, {
      credentials: 'include',
    })

    if (!response.ok) {
      router.replace('/')
      return
    }

    const data = await response.json()

    email.value = data.email
    name.value = data.name || ''
    profileImage.value = data.profile_image || ''
    joinedAt.value = data.joined_at || ''
    memberStatus.value = data.member_status || 'active'
    hiddenSensitiveTypes.value = data.hidden_sensitive_types || []
  } catch (error) {
    errorMessage.value = '사용자 정보를 불러오지 못했습니다.'
  } finally {
    loading.value = false
  }
}

function openFilePicker() {
  fileInput.value?.click()
}

function handleImageChange(event) {
  const file = event.target.files?.[0]

  if (!file) return

  const allowedTypes = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']

  if (!allowedTypes.includes(file.type)) {
    errorMessage.value = 'JPG, PNG, WEBP, GIF 파일만 사용할 수 있습니다.'
    event.target.value = ''
    return
  }

  if (file.size > 5 * 1024 * 1024) {
    errorMessage.value = '사진은 5MB 이하만 사용할 수 있습니다.'
    event.target.value = ''
    return
  }

  const reader = new FileReader()

  reader.onload = () => {
    profileImage.value = reader.result
    errorMessage.value = ''
    successMessage.value = ''
  }

  reader.onerror = () => {
    errorMessage.value = '이미지를 읽지 못했습니다.'
  }

  reader.readAsDataURL(file)
}

function removeImage() {
  profileImage.value = ''
  if (fileInput.value) {
    fileInput.value.value = ''
  }
}

async function saveProfile() {
  errorMessage.value = ''
  successMessage.value = ''

  if (!name.value.trim()) {
    errorMessage.value = '이름을 입력해주세요.'
    return
  }

  saving.value = true

  try {
    const response = await fetch(`${API_URL}/api/account`, {
      method: 'PUT',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        name: name.value.trim(),
        profile_image: profileImage.value,
        hidden_sensitive_types: hiddenSensitiveTypes.value,
      }),
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.error || '저장에 실패했습니다.')
    }

    successMessage.value = '계정 설정이 저장되었습니다.'
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    saving.value = false
  }
}

onMounted(loadProfile)
</script>

<template>
  <main class="account-page">
    <header class="topbar">
      <button class="back-button" @click="router.back()">
        <ArrowLeft :size="21" />
      </button>

      <h1>계정 설정</h1>
    </header>

    <section v-if="loading" class="loading">불러오는 중...</section>

    <section v-else class="content">
      <div class="profile-section">
        <div class="profile-image-wrapper">
          <img v-if="profileImage" :src="profileImage" class="profile-image" alt="프로필 사진" />

          <div v-else class="default-profile">
            <User :size="42" />
          </div>

          <button class="camera-button" @click="openFilePicker" aria-label="프로필 사진 변경">
            <Camera :size="17" />
          </button>
        </div>

        <input
          ref="fileInput"
          type="file"
          accept="image/png,image/jpeg,image/webp,image/gif"
          hidden
          @change="handleImageChange"
        />

        <div class="image-actions">
          <button class="change-image" @click="openFilePicker">사진 변경</button>

          <button v-if="profileImage" class="remove-image" @click="removeImage">
            <Trash2 :size="15" />
            사진 삭제
          </button>
        </div>
      </div>

      <div class="form-section">
        <label for="email">이메일</label>
        <input id="email" :value="email" type="email" disabled />

        <label for="name">이름</label>
        <input
          id="name"
          v-model="name"
          type="text"
          maxlength="30"
          placeholder="사용할 이름을 입력하세요"
        />

        <label for="joined-at">가입일</label>
        <input id="joined-at" :value="joinedAt" type="text" disabled />

        <label for="member-status">회원 상태</label>
        <input id="member-status" :value="formatMemberStatus(memberStatus)" type="text" disabled />

        <p class="description">설정한 이름과 프로필 사진은 다른 기기에서도 동일하게 표시됩니다.</p>
      </div>

      <div class="sensitive-section">
        <div class="sensitive-title">민감 콘텐츠 숨김</div>
        <fieldset class="sensitive-settings" aria-label="민감 콘텐츠 숨김">
          <p>선택한 유형의 다른 사람 게시글은 목록에서 표시하지 않습니다.</p>
          <label v-for="option in sensitiveOptions" :key="option.value">
            <input v-model="hiddenSensitiveTypes" type="checkbox" :value="option.value" />
            {{ option.label }}
          </label>
        </fieldset>
      </div>

      <p v-if="errorMessage" class="error-message">
        {{ errorMessage }}
      </p>

      <p v-if="successMessage" class="success-message">
        {{ successMessage }}
      </p>

      <button class="save-button" :disabled="saving" @click="saveProfile">
        <Save :size="17" />
        {{ saving ? '저장 중...' : '변경사항 저장' }}
      </button>
    </section>
  </main>
</template>

<style scoped>
* {
  box-sizing: border-box;
}

.account-page {
  min-height: 100vh;
  background: #f8fafc;
  color: #172033;
  padding: 0 20px 40px;
}

.topbar {
  height: 64px;
  display: flex;
  align-items: center;
  gap: 14px;
  max-width: 520px;
  margin: 0 auto;
}

.topbar h1 {
  font-size: 18px;
  font-weight: 700;
}

.back-button {
  width: 38px;
  height: 38px;
  border: 0;
  border-radius: 12px;
  background: white;
  color: #334155;
  display: grid;
  place-items: center;
  cursor: pointer;
}

.content {
  max-width: 520px;
  margin: 32px auto 0;
  background: white;
  padding: 28px 22px;
  border-radius: 20px;
  border: 1px solid #e8edf3;
}

.profile-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-bottom: 30px;
  border-bottom: 1px solid #edf0f4;
}

.profile-image-wrapper {
  position: relative;
  width: 112px;
  height: 112px;
}

.profile-image,
.default-profile {
  width: 112px;
  height: 112px;
  border-radius: 50%;
}

.profile-image {
  object-fit: cover;
  border: 1px solid #e5e7eb;
}

.default-profile {
  display: grid;
  place-items: center;
  background: #edf2f7;
  color: #64748b;
}

.camera-button {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 34px;
  height: 34px;
  border: 3px solid white;
  border-radius: 50%;
  background: #2563eb;
  color: white;
  display: grid;
  place-items: center;
  cursor: pointer;
}

.image-actions {
  display: flex;
  gap: 10px;
  margin-top: 16px;
}

.change-image,
.remove-image {
  display: flex;
  align-items: center;
  gap: 6px;
  border: 0;
  border-radius: 9px;
  padding: 9px 13px;
  font-size: 13px;
  cursor: pointer;
}

.change-image {
  background: #eff6ff;
  color: #2563eb;
}

.remove-image {
  background: #fff1f2;
  color: #e11d48;
}

.form-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-top: 25px;
}

.sensitive-settings {
  margin-top: 6px;
  padding: 16px;
  border: 1px solid #fed7aa;
  border-radius: 12px;
  background: #fffaf5;
}

.sensitive-title {
  font: inherit;
  font-size: 13px;
  font-weight: 700;
  white-space: nowrap;
}

.sensitive-settings label {
  display: inline-flex;
  gap: 6px;
  margin: 8px 18px 0 0;
  font: inherit;
  font-size: 13px;
  white-space: nowrap;
}

.sensitive-settings input {
  width: 16px;
  height: 16px;
  margin: 0;
  accent-color: #2563eb;
}

.sensitive-settings p {
  margin: 6px 0;
  color: #64748b;
  font-size: 13px;
}

.form-section label {
  margin-top: 10px;
  font-size: 13px;
  font-weight: 700;
  color: #475569;
}

.form-section input {
  width: 100%;
  height: 46px;
  border: 1px solid #dce3ec;
  border-radius: 10px;
  padding: 0 13px;
  outline: none;
  font-size: 14px;
  color: #172033;
}

.form-section input:focus {
  border-color: #3b82f6;
}

.form-section input:disabled {
  background: #f1f5f9;
  color: #64748b;
}

.description {
  color: #94a3b8;
  font-size: 12px;
  line-height: 1.6;
  margin: 2px 0 8px;
}

.error-message,
.success-message {
  font-size: 13px;
  margin: 16px 0 0;
}

.error-message {
  color: #dc2626;
}

.success-message {
  color: #16a34a;
}

.save-button {
  width: 100%;
  height: 48px;
  margin-top: 24px;
  border: 0;
  border-radius: 11px;
  background: #2563eb;
  color: white;
  font-size: 14px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  cursor: pointer;
}

.save-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.loading {
  text-align: center;
  padding: 80px 0;
  color: #64748b;
}
</style>
