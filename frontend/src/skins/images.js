// 이미지로 꾸미는 스킨 (선택 사항). 넣을 파일과 그리는 방법은 README.md
//
// skins/<id>/ 폴더의 모서리·테두리 이미지를 액자 한 장으로 합쳐 CSS 변수로 넘긴다.
// 이미지는 그 스킨을 고르거나 설정 화면에서 미리볼 때만 내려받는다.

// 파일 이름(확장자 제외) → 역할. 영어와 한글 이름을 모두 받는다
const ROLES = {
  corner: 'corner',
  모서리: 'corner',
  edge: 'edge',
  테두리: 'edge',
  background: 'background',
  배경: 'background',
  surface: 'surface',
  카드: 'surface',
  button: 'button',
  버튼: 'button',
  'small-button': 'smallButton',
  작은버튼: 'smallButton',
  badge: 'badge',
  분류표: 'badge',
  avatar: 'avatar',
  프로필: 'avatar',
  divider: 'divider',
  구분선: 'divider',
  topbar: 'topbar',
  상단바: 'topbar',
}
const REQUIRED = ['corner', 'edge']
// 주소만 넘기면 되는 선택 이미지. 그리는 방식은 assets/theme.css에 있다
const OPTIONAL_VARIABLES = {
  background: '--bg-image',
  surface: '--surface-image',
  button: '--button-image',
  smallButton: '--small-button-image',
  badge: '--badge-image',
  avatar: '--avatar-image',
  divider: '--divider-image',
  topbar: '--topbar-image',
}

const FILES = import.meta.glob(['./*/*.{png,webp}', '!./_*/**'], {
  eager: true,
  query: '?url',
  import: 'default',
})

// { dancheong: { corner: '주소', edge: '주소', ... } }
const imagesBySkin = {}
for (const [path, url] of Object.entries(FILES)) {
  const [, id, file] = path.split('/')
  // macOS는 한글 파일 이름을 자모로 풀어서 저장하기도 하므로 합쳐서 비교한다
  const role = ROLES[file.replace(/\.\w+$/, '').normalize('NFC')]
  if (role) (imagesBySkin[id] ??= {})[role] = url
  else console.warn(`[스킨] 알 수 없는 이미지 이름이라 쓰지 않습니다: skins/${id}/${file}`)
}

for (const [id, images] of Object.entries(imagesBySkin)) {
  const missing = REQUIRED.filter((role) => !images[role])
  if (missing.length) {
    console.warn(`[스킨] skins/${id}/에 필수 이미지가 없어 이미지를 적용하지 않습니다: ${missing}`)
    delete imagesBySkin[id]
  }
}

async function loadImage(url) {
  const image = new Image()
  image.src = url
  await image.decode()
  return image
}

// 왼쪽 위 모서리와 위쪽 테두리로 액자 전체(border-image용 3×3 그림)를 만든다.
// 모서리는 좌우·상하로 뒤집고, 왼쪽·오른쪽 테두리는 위쪽 테두리를 세워서 쓴다.
async function buildFrame(corner, edge) {
  const c = Math.max(corner.naturalWidth, corner.naturalHeight)
  const length = edge.naturalWidth
  const thickness = Math.min(edge.naturalHeight, c)
  const size = c * 2 + length

  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  const context = canvas.getContext('2d')

  for (const [flipX, flipY] of [
    [1, 1],
    [-1, 1],
    [1, -1],
    [-1, -1],
  ]) {
    context.setTransform(flipX, 0, 0, flipY, flipX < 0 ? size : 0, flipY < 0 ? size : 0)
    context.drawImage(corner, 0, 0, c, c)
  }
  context.setTransform(1, 0, 0, 1, 0, 0) // 위
  context.drawImage(edge, c, 0, length, thickness)
  context.setTransform(1, 0, 0, -1, 0, size) // 아래
  context.drawImage(edge, c, 0, length, thickness)
  context.setTransform(0, 1, 1, 0, 0, 0) // 왼쪽
  context.drawImage(edge, c, 0, length, thickness)
  context.setTransform(0, 1, -1, 0, size, 0) // 오른쪽
  context.drawImage(edge, c, 0, length, thickness)

  const blob = await new Promise((resolve) => canvas.toBlob(resolve))
  return { url: URL.createObjectURL(blob), slice: c }
}

async function applyImages(id, images) {
  // 그림이 하나씩 나타나지 않도록 전부 받은 뒤 한 번에 적용한다
  const loaded = {}
  await Promise.all(
    Object.entries(images).map(async ([role, url]) => (loaded[role] = await loadImage(url))),
  )
  const frame = await buildFrame(loaded.corner, loaded.edge)

  const lines = [`--frame-image: url("${frame.url}")`, `--frame-slice: ${frame.slice}`]
  for (const [role, variable] of Object.entries(OPTIONAL_VARIABLES)) {
    if (images[role]) lines.push(`${variable}: url("${images[role]}")`)
  }

  if (images.avatar) lines.push('--avatar-room: 1')

  const style = document.createElement('style')
  style.textContent = `[data-skin='${id}'] { ${lines.join('; ')} }`
  document.head.append(style)
}

const requests = {}

// 이미지를 못 불러와도 CSS에 적은 색과 테두리는 그대로 보인다
export function loadSkinImages(id) {
  const images = imagesBySkin[id]
  if (!images) return Promise.resolve()
  return (requests[id] ??= applyImages(id, images).catch((error) => {
    delete requests[id] // 다음에 다시 시도
    console.warn(`[스킨] ${id} 이미지를 불러오지 못했습니다.`, error)
  }))
}

// 설정 화면의 미리보기용
export function loadAllSkinImages() {
  return Promise.all(Object.keys(imagesBySkin).map(loadSkinImages))
}
