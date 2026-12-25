<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Backpack, Check, Lock } from 'lucide-vue-next'
import SkinPreview from '../components/SkinPreview.vue'
import { getSkin, setSkin } from '../theme'
import { loadAllSkinImages } from '../skins/images'
import { loadInventory } from '../inventory'

const router = useRouter()

const skins = ref([])
const loading = ref(true)
const errorMessage = ref('')
const notice = ref('')

const equippedId = ref(getSkin())
const selectedId = ref(equippedId.value)

const selected = computed(() => skins.value.find((skin) => skin.id === selectedId.value))
const ownedCount = computed(() => skins.value.filter((skin) => skin.owned).length)

const selectedStatus = computed(() => {
  if (!selected.value.owned) return '아직 받지 않은 테마입니다.'
  if (selected.value.id === 'default') return '모두에게 기본으로 지급된 테마입니다.'
  if (!selected.value.acquiredAt) return '완장 권한으로 쓸 수 있는 테마입니다.'
  return `${new Date(selected.value.acquiredAt).toLocaleDateString('ko-KR')}에 받았습니다.`
})

function equip() {
  if (!selected.value.owned) return
  setSkin(selectedId.value)
  equippedId.value = selectedId.value
  notice.value = ''
}

async function load() {
  loading.value = true
  errorMessage.value = ''
  try {
    const inventory = await loadInventory()
    skins.value = inventory.skins
    equippedId.value = getSkin()
    if (inventory.unequipped) {
      selectedId.value = equippedId.value
      notice.value = `'${inventory.unequipped}' 테마를 더 이상 쓸 수 없어 기본 테마로 바꿨습니다.`
    }
  } catch (error) {
    if (error.status === 401) {
      router.replace('/')
      return
    }
    errorMessage.value = '보관함을 불러오지 못했습니다.'
  }
  loading.value = false
}

onMounted(() => {
  loadAllSkinImages()
  load()
})
</script>

<template>
  <main class="inventory-page">
    <header class="topbar">
      <button class="back-button" aria-label="뒤로가기" @click="router.push('/home')">
        <ArrowLeft :size="21" />
      </button>
      <Backpack :size="19" />
      <h1>보관함</h1>
    </header>

    <div v-if="loading" class="content state">불러오는 중...</div>

    <div v-else-if="errorMessage" class="content state">
      <p>{{ errorMessage }}</p>
      <button class="retry-button" @click="load">다시 시도</button>
    </div>

    <section v-else class="content">
      <p v-if="notice" class="notice" role="status">{{ notice }}</p>

      <div class="detail">
        <SkinPreview :skin="selected.id" large />
        <div class="detail-info">
          <h2>{{ selected.name }}</h2>
          <p>{{ selected.description }}</p>
          <p class="detail-status">{{ selectedStatus }}</p>
          <button
            class="equip-button"
            :disabled="!selected.owned || selected.id === equippedId"
            @click="equip"
          >
            {{ selected.id === equippedId ? '장착 중' : selected.owned ? '장착하기' : '잠겨 있음' }}
          </button>
        </div>
      </div>

      <div class="slots-heading">
        <h2>테마</h2>
        <span>{{ skins.length }}개 중 {{ ownedCount }}개 보유</span>
      </div>

      <div class="slots">
        <button
          v-for="skin in skins"
          :key="skin.id"
          type="button"
          class="slot"
          :class="{ selected: skin.id === selectedId, locked: !skin.owned }"
          :aria-pressed="skin.id === selectedId"
          @click="selectedId = skin.id"
        >
          <SkinPreview :skin="skin.id" />
          <span class="slot-name">{{ skin.name }}</span>
          <span v-if="skin.id === equippedId" class="slot-mark equipped">
            <Check :size="13" /> 장착 중
          </span>
          <span v-else-if="!skin.owned" class="slot-mark"><Lock :size="13" /> 잠김</span>
        </button>
      </div>

      <p class="description">
        장착한 테마는 이 기기에만 적용됩니다. 라이트·다크와 글꼴은 계정 설정에서 바꿀 수 있습니다.
      </p>
    </section>
  </main>
</template>

<style scoped>
* {
  box-sizing: border-box;
}

.inventory-page {
  min-height: 100vh;
  padding: 0 20px 40px;
  background: transparent;
  color: var(--color-text);
}

.topbar {
  display: flex;
  align-items: center;
  gap: 10px;
  max-width: 640px;
  height: 64px;
  margin: 0 auto;
}

.topbar h1 {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
}

.back-button {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  margin-right: 4px;
  border: 0 solid;
  border-radius: calc(12px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text);
  cursor: pointer;
  border-image: var(--small-button-frame);
}

.content {
  max-width: 640px;
  margin: 16px auto 0;
  padding: 22px;
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(20px * var(--radius-scale));
  background: var(--color-surface);
  box-shadow: var(--shadow-surface);
  border-image: var(--frame);
  background-image: var(--surface-image);
}

.state {
  padding: 48px 22px;
  color: var(--color-text-muted);
  text-align: center;
}

.retry-button {
  padding: 10px 16px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text-secondary);
  font: inherit;
  font-size: 14px;
  cursor: pointer;
  border-image: var(--small-button-frame);
}

.notice {
  margin: 0 0 16px;
  padding: 12px;
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-warning-soft);
  color: var(--color-warning);
  font-size: 13px;
}

.detail {
  display: grid;
  grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
  align-items: center;
  gap: 20px;
}

.detail-info h2 {
  margin: 0 0 6px;
  font-size: 20px;
}

.detail-info p {
  margin: 0 0 6px;
  color: var(--color-text-secondary);
  font-size: 14px;
}

.detail-info .detail-status {
  color: var(--color-text-muted);
  font-size: 13px;
}

.equip-button {
  width: 100%;
  min-height: 44px;
  margin-top: 10px;
  border: 0 solid;
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-primary);
  color: var(--color-on-primary);
  font: inherit;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  border-image: var(--button-frame);
}

.equip-button:disabled {
  background: var(--color-surface-muted);
  color: var(--color-text-muted);
  cursor: default;
  border-image-source: none;
}

.slots-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin: 26px 0 12px;
  padding-top: 20px;
  border-top: var(--border-width) var(--border-style) var(--color-divider);
  border-image: var(--divider-top);
}

.slots-heading h2 {
  margin: 0;
  font-size: 16px;
}

.slots-heading span {
  color: var(--color-text-muted);
  font-size: 13px;
}

.slots {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.slot {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px 8px 10px;
  border: 0;
  border-radius: calc(12px * var(--radius-scale));
  background: var(--color-surface-muted);
  color: var(--color-text);
  box-shadow: 0 0 0 1px var(--color-border-strong);
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.slot.selected {
  box-shadow: 0 0 0 3px var(--color-primary);
}

.slot:focus-visible {
  outline: 3px solid var(--color-text);
  outline-offset: 4px;
}

.slot.locked :deep(.skin-preview) {
  filter: grayscale(1);
  opacity: 0.55;
}

.slot-name {
  margin-top: 4px;
  font-size: 14px;
  font-weight: 700;
}

.slot-mark {
  display: flex;
  align-items: center;
  gap: 3px;
  color: var(--color-text-muted);
  font-size: 12px;
}

.slot-mark.equipped {
  color: var(--color-link);
  font-weight: 700;
}

.description {
  margin: 18px 0 0;
  color: var(--color-text-muted);
  font-size: 12px;
}

@media (max-width: 560px) {
  .detail {
    grid-template-columns: minmax(0, 1fr);
  }

  .slots {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
