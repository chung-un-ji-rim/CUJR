// 앱 전체에서 쓰는 환경 설정. 화면 코드에 주소를 직접 적지 말고 여기서 가져다 쓴다.

// 백엔드 주소.
// - 빌드 결과: 빈 값 = 지금 열려 있는 주소로 요청한다. 도메인이 바뀌어도 다시 빌드할 필요가 없다.
//   (화면을 서비스하는 서버가 /api, /auth를 백엔드로 넘겨야 한다)
// - 개발 서버(npm run dev): 로컬 백엔드로 직접 요청한다.
// - 화면과 API의 주소가 다르게 배포할 때만 VITE_API_URL로 지정한다.
export const API_URL =
  import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:5000' : '')

// 서버가 준 프로필 사진 값을 <img> 주소로 바꾼다.
// 서버에 저장된 사진은 /api/...로 오므로 백엔드 주소를 붙이고, 외부 주소와 방금 고른 사진(data:)은 그대로 쓴다.
export function profileImageSrc(image) {
  return image?.startsWith('/api/') ? API_URL + image : image
}
