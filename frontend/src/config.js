// 앱 전체에서 쓰는 환경 설정. 화면 코드에 주소를 직접 적지 말고 여기서 가져다 쓴다.

// 백엔드 주소. 빌드할 때 VITE_API_URL로 정해지고(ngrok 등), 없으면 로컬 개발 서버.
export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'
