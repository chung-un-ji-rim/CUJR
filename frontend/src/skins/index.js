// 스킨(꾸미기 테마) 목록. 추가 방법은 README.md
// id는 CSS 파일 이름, 파일 안의 [data-skin='...']과 같아야 한다.
// free: 지급받지 않아도 모두가 쓸 수 있는 스킨. 바꾸면 backend/api/inventory.py의 FREE_SKINS도 같이 바꿀 것.
export const SKINS = [
  { id: 'cheongun', name: '청운', description: '하늘빛 구름과 대나무, 책장 캘린더', free: true },
  // id가 'default'지만 기본 테마는 아니다: 스킨 CSS 없이 theme.css만 쓰는 예전 기본 모양
  { id: 'default', name: '클래식', description: '청운지림의 예전 기본 모양', free: true },
  { id: 'forest', name: '지림', description: '숲빛 초록, 둥근 모서리' },
  { id: 'hanji', name: '한지', description: '종이 바탕, 각진 모서리' },
  { id: 'blossom', name: '벚꽃', description: '연분홍, 아주 둥근 모서리' },
  { id: 'blueprint', name: '청사진', description: '파란 점선 테두리' },
  { id: 'retro', name: '레트로', description: '굵은 테두리와 그림자' },
  { id: 'dancheong', name: '단청', description: '그림 액자와 버튼, 처마 장식' },
]

// 고르지 않은 사람에게 보이는 기본 테마. 바꾸면 index.html의 인라인 스크립트와 theme-color,
// vite.config.js의 manifest 색도 같이 바꿀 것.
export const DEFAULT_SKIN = 'cheongun'

// 이 폴더의 CSS를 모두 불러온다 (_로 시작하는 템플릿 제외)
import.meta.glob(['./*.css', '!./_*.css'], { eager: true })
