// 스킨(꾸미기 테마) 목록. 추가 방법은 README.md
// id는 CSS 파일 이름, 파일 안의 [data-skin='...']과 같아야 한다.
export const SKINS = [
  { id: 'default', name: '기본', description: '청운지림 기본 모양' },
  { id: 'forest', name: '지림', description: '숲빛 초록, 둥근 모서리' },
  { id: 'hanji', name: '한지', description: '종이 바탕, 각진 모서리' },
  { id: 'blossom', name: '벚꽃', description: '연분홍, 아주 둥근 모서리' },
  { id: 'blueprint', name: '청사진', description: '파란 점선 테두리' },
  { id: 'retro', name: '레트로', description: '굵은 테두리와 그림자' },
  { id: 'dancheong', name: '단청', description: '그림 액자와 버튼, 처마 장식' },
]

// 이 폴더의 CSS를 모두 불러온다 (_로 시작하는 템플릿 제외)
import.meta.glob(['./*.css', '!./_*.css'], { eager: true })
