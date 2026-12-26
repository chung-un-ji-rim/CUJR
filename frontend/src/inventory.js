// 꾸미기 화면: 어떤 테마(스킨)를 쓸 수 있는지 서버에 물어본다. 장착한 테마는 theme.js가 기기에 저장한다.
import { SKINS, DEFAULT_SKIN } from './skins'
import { getSkin, setSkin } from './theme'
import { API_URL } from './config'

// SKINS에 owned(쓸 수 있는지)와 acquiredAt(지급받은 시각, 기록이 없으면 '')을 붙여 돌려준다.
// 지금 장착한 테마를 더는 쓸 수 없으면 기본 테마로 되돌리고 그 이름을 unequipped에 담는다.
export async function loadInventory() {
  const response = await fetch(`${API_URL}/api/inventory`, { credentials: 'include' })
  if (!response.ok) {
    const error = new Error('테마를 불러오지 못했습니다.')
    error.status = response.status
    throw error
  }
  const data = await response.json()

  const acquired = new Map(data.skins.map((skin) => [skin.id, skin.acquired_at]))
  const skins = SKINS.map((skin) => ({
    ...skin,
    owned: skin.free || data.owns_all || acquired.has(skin.id),
    acquiredAt: acquired.get(skin.id) || '',
  }))

  const current = skins.find((skin) => skin.id === getSkin())
  if (current.owned) return { skins, unequipped: '' }
  setSkin(DEFAULT_SKIN)
  return { skins, unequipped: current.name }
}

// 회수된 테마를 쓰고 있으면 기본 테마로 되돌린다. 앱을 열 때 한 번이면 충분하고, 실패하면 다음에 다시 확인한다.
let checked = false

export async function checkEquippedSkin() {
  if (checked) return
  checked = true
  try {
    await loadInventory()
  } catch {
    checked = false
  }
}
