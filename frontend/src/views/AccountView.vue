<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Camera, Trash2, Save, User, Monitor, Sun, Moon, Check } from 'lucide-vue-next'
import { getTheme, setTheme, getSkin, setSkin, getFont, setFont, loadAllFonts } from '../theme'
import { SKINS } from '../skins'
import { loadAllSkinImages } from '../skins/images'
import InstallAppButton from '../components/InstallAppButton.vue'
import { isInstalled } from '../install'
import { sensitiveOptions, limits, loadPostSettings } from '../post_settings'
import { API_URL } from '../config'

const router = useRouter()

// 테마: 이 기기에만 저장되고 누르는 즉시 적용 (아래 "변경사항 저장"과 무관)
const theme = ref(getTheme())
const themeOptions = [
  { value: 'system', label: '시스템 설정', icon: Monitor },
  { value: 'light', label: '라이트', icon: Sun },
  { value: 'dark', label: '다크', icon: Moon },
]

function chooseTheme(value) {
  theme.value = value
  setTheme(value)
}

// 스킨: 색·테두리·모서리를 바꾸는 꾸미기 테마. 라이트/다크와 따로 고른다
const skin = ref(getSkin())

function chooseSkin(id) {
  skin.value = id
  setSkin(id)
}

// 미리보기 카드에 이미지 스킨도 보이게 한다
loadAllSkinImages()

// 글꼴: 테마와 마찬가지로 이 기기에만 저장되고 즉시 적용
// family는 버튼에 그 글꼴로 미리보기를 보여주기 위한 것 (assets/fonts.css와 같은 이름)
const font = ref(getFont())
const fontOptions = [
  { value: 'default', label: '기본', family: '' },
  { value: 'pretendard', label: 'Pretendard', family: "'Pretendard Variable', sans-serif" },
  { value: 'nanum-gothic', label: '나눔고딕', family: "'Nanum Gothic', sans-serif" },
  { value: 'nanum-myeongjo', label: '나눔명조', family: "'Nanum Myeongjo', serif" },
  { value: 'noto-sans-kr', label: 'Noto Sans KR', family: "'Noto Sans KR Variable', sans-serif" },
]

function chooseFont(value) {
  font.value = value
  setFont(value)
}

// 글꼴 버튼마다 그 글꼴로 미리보기를 보여주기 위해, 이 화면에서는 모든 글꼴을 불러온다
loadAllFonts()

const name = ref('')
const email = ref('')
const profileImage = ref('')
const joinedAt = ref('')
const memberStatus = ref('active')
const hiddenSensitiveTypes = ref([])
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

  const maxMb = limits.value.profile_image_mb ?? 5
  if (file.size > maxMb * 1024 * 1024) {
    errorMessage.value = `사진은 ${maxMb}MB 이하만 사용할 수 있습니다.`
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

onMounted(() => {
  loadPostSettings().catch((error) => {
    errorMessage.value = error.message
  })
  loadProfile()
})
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
          :maxlength="limits.name"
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

      <div class="theme-section">
        <div class="theme-title">화면 밝기</div>
        <div class="theme-options" role="radiogroup" aria-label="화면 밝기">
          <button
            v-for="option in themeOptions"
            :key="option.value"
            type="button"
            role="radio"
            :aria-checked="theme === option.value"
            :class="{ active: theme === option.value }"
            @click="chooseTheme(option.value)"
          >
            <component :is="option.icon" :size="16" />
            {{ option.label }}
          </button>
        </div>
        <p class="theme-description">이 기기에만 적용되며, 선택하는 즉시 바뀝니다.</p>
      </div>

      <div class="theme-section">
        <div class="theme-title">테마</div>
        <div class="skin-options" role="radiogroup" aria-label="테마">
          <!-- data-skin을 버튼에 붙이면 그 버튼 안에서만 해당 스킨이 적용돼 미리보기가 된다 -->
          <button
            v-for="option in SKINS"
            :key="option.id"
            type="button"
            role="radio"
            :data-skin="option.id"
            :aria-checked="skin === option.id"
            @click="chooseSkin(option.id)"
          >
            <span class="skin-sample" aria-hidden="true">
              <span class="skin-sample-avatar"></span>
              <span class="skin-sample-line"></span>
              <span class="skin-sample-button"></span>
            </span>
            <span class="skin-name">
              {{ option.name }}
              <Check v-if="skin === option.id" :size="15" />
            </span>
            <span class="skin-description">{{ option.description }}</span>
          </button>
        </div>
        <p class="theme-description">이 기기에만 적용되며, 선택하는 즉시 바뀝니다.</p>
      </div>

      <div class="theme-section">
        <div class="theme-title">글꼴</div>
        <div class="font-options" role="radiogroup" aria-label="글꼴">
          <button
            v-for="option in fontOptions"
            :key="option.value"
            type="button"
            role="radio"
            :aria-checked="font === option.value"
            :class="{ active: font === option.value }"
            :style="option.family ? { fontFamily: option.family } : undefined"
            @click="chooseFont(option.value)"
          >
            <span class="font-name">{{ option.label }}</span>
            <span class="font-sample">가나다 지식의 숲 Aa 123</span>
          </button>
        </div>
        <p class="theme-description">이 기기에만 적용되며, 선택하는 즉시 바뀝니다.</p>
      </div>

      <div v-if="!isInstalled" class="theme-section">
        <div class="theme-title">앱 설치</div>
        <InstallAppButton />
        <p class="theme-description">홈 화면에 추가하면 앱처럼 바로 열 수 있습니다.</p>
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
  background: transparent;
  color: var(--color-text);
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
  border-radius: calc(12px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text);
  display: grid;
  place-items: center;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.content {
  max-width: 520px;
  margin: 32px auto 0;
  background: var(--color-surface);
  padding: 28px 22px;
  border-radius: calc(20px * var(--radius-scale));
  box-shadow: var(--shadow-surface);
  border: var(--border-width) var(--border-style) var(--color-border);
  border-image: var(--frame);
  background-image: var(--surface-image);
}

.profile-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-bottom: 30px;
  border-bottom: var(--border-width) var(--border-style) var(--color-divider);
  border-image: var(--divider-bottom);
}

.profile-image-wrapper {
  position: relative;
  width: 112px;
  height: 112px;
  margin-bottom: calc(112px * var(--avatar-outset) * var(--avatar-room)); /* 액자가 아래 버튼과 겹치지 않게 */
}

.profile-image,
.default-profile {
  width: 112px;
  height: 112px;
  border-radius: var(--radius-avatar);
  border: 0 solid;
  border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(112px * var(--avatar-outset)) stretch;
  box-shadow: 0 0 0 calc(112px * var(--avatar-outset)) transparent;
}

.profile-image {
  object-fit: cover;
  border-width: var(--border-width);
  border-style: var(--border-style);
  border-color: var(--color-border);
}

.default-profile {
  display: grid;
  place-items: center;
  background: var(--color-divider);
  color: var(--color-text-muted);
}

.camera-button {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 34px;
  height: 34px;
  border: 3px solid var(--color-surface);
  border-radius: 50%;
  background: var(--color-primary);
  color: var(--color-on-primary);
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
  border-radius: calc(9px * var(--radius-scale));
  padding: 9px 13px;
  font-size: 13px;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.change-image {
  background: var(--color-primary-soft);
  color: var(--color-link);
}

.remove-image {
  background: var(--color-danger-soft);
  color: var(--color-danger);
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
  border: var(--border-width) var(--border-style) var(--color-warning-soft-border);
  border-radius: calc(12px * var(--radius-scale));
  background: var(--color-warning-soft);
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
  accent-color: var(--color-primary);
}

.sensitive-settings p {
  margin: 6px 0;
  color: var(--color-text-muted);
  font-size: 13px;
}

.theme-title {
  font-size: 13px;
  font-weight: 700;
}

.theme-options {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-top: 8px;
}

.theme-options button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 8px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text-secondary);
  font: inherit;
  font-size: 13px;
  cursor: pointer;
  border-image: var(--small-button-frame);
}

.theme-options button.active {
  border-color: var(--color-primary);
  background: var(--color-primary-soft);
  color: var(--color-link);
  font-weight: 700;
}

.skin-options {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 8px;
}

.skin-options button {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px;
  border: 0;
  border-radius: calc(12px * var(--radius-scale));
  background: var(--color-bg) var(--bg-image);
  color: var(--color-text);
  box-shadow: 0 0 0 1px var(--color-border-strong);
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.skin-options button[aria-checked='true'] {
  box-shadow: 0 0 0 3px var(--color-primary);
}

.skin-sample {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  padding: 10px;
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(15px * var(--radius-scale));
  background: var(--color-surface);
  box-shadow: var(--shadow-surface);
  border-image: var(--frame);
  border-image-width: calc(var(--frame-size) * 0.6); /* 작은 미리보기에 맞춤 */
  background-image: var(--surface-image);
}

.skin-sample-avatar {
  width: 20px;
  height: 20px;
  border-radius: var(--radius-avatar);
  background: var(--color-primary-soft-border);
  border: 0 solid;
  border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(20px * var(--avatar-outset)) stretch;
  box-shadow: 0 0 0 calc(20px * var(--avatar-outset)) transparent;
}

.skin-sample-line {
  flex: 1;
  height: 5px;
  background: var(--color-text-subtle);
}

.skin-sample-button {
  width: 30px;
  height: 18px;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-primary);
  border: 0 solid;
  border-image: var(--button-frame);
}

.skin-name {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 14px;
  font-weight: 700;
}

.skin-description {
  color: var(--color-text-muted);
  font-size: 12px;
}

.font-options {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 8px;
}

.font-options button {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text);
  font-size: 15px;
  text-align: left;
  cursor: pointer;
  border-image: var(--small-button-frame);
}

.font-options button.active {
  border-color: var(--color-primary);
  background: var(--color-primary-soft);
}

.font-name {
  font-weight: 700;
}

.font-sample {
  color: var(--color-text-muted);
  font-size: 13px;
  white-space: nowrap;
}

.theme-description {
  margin: 8px 0 0;
  color: var(--color-text-muted);
  font-size: 12px;
}

.form-section label {
  margin-top: 10px;
  font-size: 13px;
  font-weight: 700;
  color: var(--color-text-secondary);
}

.form-section input {
  width: 100%;
  height: 46px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: calc(10px * var(--radius-scale));
  padding: 0 13px;
  outline: none;
  font-size: 14px;
  color: var(--color-text);
}

.form-section input:focus {
  border-color: var(--color-primary);
}

.form-section input:disabled {
  background: var(--color-surface-muted);
  color: var(--color-text-muted);
}

.description {
  color: var(--color-text-subtle);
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
  color: var(--color-danger);
}

.success-message {
  color: var(--color-success);
}

.save-button {
  width: 100%;
  height: 48px;
  margin-top: 24px;
  border: 0;
  border-radius: calc(11px * var(--radius-scale));
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: 14px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--button-frame);
}

.save-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.loading {
  text-align: center;
  padding: 80px 0;
  color: var(--color-text-muted);
}
</style>
