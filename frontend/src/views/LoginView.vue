<script setup>
import AppLogo from '../components/AppLogo.vue'
import InstallAppButton from '../components/InstallAppButton.vue'
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { API_URL } from '../config'
import { getSkin } from '../theme'
import CloudIntro from '../intro/CloudIntro.vue'


const router = useRouter()

// 구름 연출은 청운(기본)과 클래식 테마의 로그인 화면에만 나온다.
// 로그인에 실패해 돌아왔을 때는 오류 문구가 바로 보이도록 가라앉은 모습에서 시작한다
const showIntro = ['cheongun', 'default'].includes(getSkin())
const introPlaying = ref(
  showIntro && !new URLSearchParams(window.location.search).has('error'),
)
const withIntro = introPlaying.value // 연출이 끝나도 바꾸지 않는다: 중간에 빼면 남은 움직임이 끊긴다
const cloudIntro = ref(null)

// 연출 중에는 버튼이 아직 안 보이므로 누를 수 없다(inert). 화면을 누르면 끊지 않고 빠르게 넘긴다
function speedUpIntro() {
  if (!introPlaying.value) return
  document.getAnimations().forEach((animation) => (animation.playbackRate = 2.5))
}

// 구름이 화면을 다 덮을 때까지 기다린다. 다른 테마에서는 바로 끝난다
function coverWithClouds() {
  introPlaying.value = false
  return cloudIntro.value?.cover()
}

// 구글 화면에서 뒤로 가기로 돌아오면 떠나기 직전 모습(덮인 구름, 눌린 버튼)이 되살아나므로 되돌린다
function handlePageShow(event) {
  if (!event.persisted) return
  loading.value = false
  cloudIntro.value?.uncover()
}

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
    const [response] = await Promise.all([
      fetch(`${API_URL}/auth/preview`, {
        method: 'POST',
        credentials: 'include',
      }),
      coverWithClouds(),
    ])
    if (!response.ok) throw new Error()
    router.push('/home')
  } catch {
    errorMessage.value = '미리보기 로그인에 실패했습니다.'
    cloudIntro.value?.uncover()
  } finally {
    previewLoading.value = false
  }
}

async function loginWithGoogle() {
  loading.value = true
  errorMessage.value = ''

  await coverWithClouds()
  window.location.href = `${API_URL}/auth/google`
}

onBeforeUnmount(() => window.removeEventListener('pageshow', handlePageShow))

onMounted(() => {
  window.addEventListener('pageshow', handlePageShow)
  // 연출이 끝났다는 신호가 오지 않아도 버튼은 쓸 수 있게 한다
  setTimeout(() => (introPlaying.value = false), 5000)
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
  <main class="home" :class="{ 'with-intro': withIntro }" @pointerdown="speedUpIntro">
    <CloudIntro v-if="showIntro" ref="cloudIntro" :playing="introPlaying" @done="introPlaying = false" />
    <div class="content">
      <h1 class="logo"><AppLogo height="120px" /></h1>

      <p v-if="errorMessage" class="error">
        {{ errorMessage }}
      </p>

      <!-- 버튼끼리는 로고와의 간격(32px)보다 좁게 -->
      <div class="login-actions" :inert="introPlaying">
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
  align-items: flex-start;
  background: var(--color-surface);
  padding: 24px;
  box-sizing: border-box;
}

.content {
  /* 버튼은 서버 응답을 받고 나타난다. 가운데 정렬로 두면 그때마다 로고가 밀리므로,
     버튼까지 다 보일 때의 높이(--content-height)로 위치를 미리 정한다.
     svh: 휴대폰 주소창이 접혀도 움직이지 않는다 */
  --content-height: 266px;
  margin-top: max(0px, calc(50svh - 24px - var(--content-height) / 2));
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

/* 버튼은 구름보다 위에 두고, 구름이 가라앉을 때 떠오르게 한다 */
.login-actions {
  position: relative;
  z-index: 2;
}

.with-intro .login-actions {
  animation: actions-in 0.4s ease-out 1.35s backwards;
}

@keyframes actions-in {
  from {
    opacity: 0;
    transform: translateY(12px);
  }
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
