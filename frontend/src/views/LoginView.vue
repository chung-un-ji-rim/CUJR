<script setup>
import AppLogo from '../components/AppLogo.vue'
import InstallAppButton from '../components/InstallAppButton.vue'
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { API_URL } from '../config'


const router = useRouter()

const loading = ref(false)
const errorMessage = ref('')

// 서버 설정에 따라 보여줄 로그인 버튼 (미리보기 서버는 게스트 로그인을 켠다)
const googleLogin = ref(null) // null = 로딩 중 (버튼 숨김), true/false = 서버 응답 반영
const previewLogin = ref(false)
const previewLoading = ref(false)

async function loadAuthOptions() {
  try {
    const response = await fetch(`${API_URL}/api/auth/options`, { credentials: 'include' })
    if (!response.ok) throw new Error()
    const data = await response.json()
    googleLogin.value = data.google_login
    previewLogin.value = data.preview_login
  } catch {
    // 옛 서버이거나 연결 실패: 구글 로그인만 보여준다
    googleLogin.value = true
  }
}

async function loginAsPreview() {
  previewLoading.value = true
  errorMessage.value = ''

  try {
    const response = await fetch(`${API_URL}/auth/preview`, {
      method: 'POST',
      credentials: 'include',
    })
    if (!response.ok) throw new Error()
    router.push('/home')
  } catch {
    errorMessage.value = '미리보기 로그인에 실패했습니다.'
  } finally {
    previewLoading.value = false
  }
}

function loginWithGoogle() {
  loading.value = true
  errorMessage.value = ''

  window.location.href = `${API_URL}/auth/google`
}

onMounted(() => {
  loadAuthOptions()

  const params = new URLSearchParams(window.location.search)
  const error = params.get('error')

  if (error === 'not_allowed') {
    errorMessage.value = '등록되지 않은 이메일 주소입니다.'
  } else if (error === 'invalid_email' || error === 'email_not_verified') {
    errorMessage.value = 'Google 이메일 인증이 필요합니다.'
  } else if (error === 'login_failed') {
    errorMessage.value = '로그인 중 오류가 발생했습니다.'
  }

  // URL의 오류 파라미터 제거
  if (error) {
    window.history.replaceState({}, '', window.location.pathname)
  }
})
</script>

<template>
  <main class="home">
    <div class="content">
      <h1 class="logo"><AppLogo height="120px" /></h1>

      <p v-if="errorMessage" class="error">
        {{ errorMessage }}
      </p>

      <!-- 버튼끼리는 로고와의 간격(32px)보다 좁게 -->
      <div class="login-actions">
        <button
          v-if="previewLogin"
          class="preview-login"
          :disabled="previewLoading"
          @click="loginAsPreview"
        >
          {{ previewLoading ? '들어가는 중...' : '로그인 없이 둘러보기' }}
        </button>

        <button
          v-if="googleLogin"
          class="google-login"
          :disabled="loading"
          @click="loginWithGoogle"
        >
          <img
            src="https://www.gstatic.com/firebasejs/ui/2.0.0/images/auth/google.svg"
            alt="Google"
          />
          <span>
            {{ loading ? '로그인 페이지로 이동 중...' : 'Google로 로그인' }}
          </span>
        </button>

        <InstallAppButton />
      </div>
    </div>
  </main>
</template>

<style scoped>
.home {
  width: 100%;
  min-height: 100dvh;
  display: flex;
  justify-content: center;
  align-items: center;
  background: var(--color-surface);
  padding: 24px;
  box-sizing: border-box;
}

.content {
  width: 100%;
  max-width: 360px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 32px;
}

.logo {
  display: flex;
  justify-content: center;
  margin: 0;
  line-height: 0;
}

.preview-login {
  width: 100%;
  height: 54px;
  border: none;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--button-frame);
}

.preview-login:disabled {
  opacity: 0.6;
  cursor: wait;
}

.login-actions {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.google-login {
  width: 100%;
  height: 54px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  background: #ffffff;
  border: 1px solid #dadce0;
  border-radius: calc(8px * var(--radius-scale));
  color: #3c4043;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
}

.google-login:disabled {
  opacity: 0.6;
  cursor: wait;
}

.google-login img {
  width: 20px;
  height: 20px;
}

.google-login:active {
  background: #f5f5f5;
}

.error {
  color: var(--color-danger);
  font-size: 14px;
  text-align: center;
  margin: -12px 0;
}
</style>
