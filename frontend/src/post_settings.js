// 글 설정: 대분야, 대분야 최대 개수, 글 유형, 민감 콘텐츠 유형, 입력 제한.
// 값은 backend/post_settings.json 한 곳에만 있고, 여기서 /api/post-options로 받아 온다.
// 화면에서는 이 파일에서 꺼내 쓰고, 한 번 받으면 앱이 열려 있는 동안 다시 요청하지 않는다.
import { ref } from 'vue'
import { API_URL } from './config'

export const postTopics = ref([])
export const postTypes = ref([])
export const maxTopics = ref(null) // 서버 값을 받기 전에는 비어 있음
export const sensitiveOptions = ref([]) // [{ value: 'politics', label: '정치' }, ...]

// 입력 제한 (글자 수·개수·MB). 화면의 maxlength 등은 숫자를 직접 적지 말고 limits.title처럼 쓴다.
// 기본값을 두지 않는다(두면 숫자 사본이 또 생김). 받기 전에는 비어 있어 maxlength가 붙지 않을 뿐,
// 서버가 같은 값으로 다시 검사하므로 제한이 풀리지는 않는다.
export const limits = ref({})

// DB에 저장된 민감 유형 값(politics 등)을 화면용 이름(정치 등)으로
export function sensitiveTypeLabel(value) {
  return sensitiveOptions.value.find((option) => option.value === value)?.label || value
}

let request = null

export function loadPostSettings() {
  if (!request) {
    request = fetch(`${API_URL}/api/post-options`, { credentials: 'include' })
      .then((response) => {
        if (!response.ok) throw new Error('글 설정을 불러오지 못했습니다.')
        return response.json()
      })
      .then((data) => {
        postTopics.value = data.topics
        postTypes.value = data.types
        maxTopics.value = data.max_topics
        sensitiveOptions.value = data.sensitive_types
        limits.value = data.limits
      })
      .catch((error) => {
        request = null // 실패하면 다음에 다시 시도
        throw error
      })
  }
  return request
}
