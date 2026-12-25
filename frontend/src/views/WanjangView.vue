<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Plus, Trash2, Shield, Users, Search, ChevronDown } from 'lucide-vue-next'
import { API_URL } from '../config'

const router = useRouter()

const addressList = ref([])
const curators = ref([])
const loading = ref(true)
const saving = ref(false)

const newEmail = ref('')
const newName = ref('')
const newHcuGeneration = ref('')
const newJirimGeneration = ref('')

const errorMessage = ref('')
const recognitionThreshold = ref(0.5)
const reportTriggerCount = ref(2)
const reportValidRatio = ref(0.5)

// 목록은 10개씩 보여주고 '더보기'로 늘린다. 검색어를 바꾸면 다시 10개부터.
const PAGE_SIZE = 10

const addressQuery = ref('')
const addressLimit = ref(PAGE_SIZE)
const filteredAddressList = computed(() => {
  const query = addressQuery.value.trim().toLowerCase()
  if (!query) return addressList.value
  return addressList.value.filter((account) => account.email.toLowerCase().includes(query))
})
const visibleAddressList = computed(() => filteredAddressList.value.slice(0, addressLimit.value))
watch(addressQuery, () => {
  addressLimit.value = PAGE_SIZE
})

const curatorQuery = ref('')
const curatorLimit = ref(PAGE_SIZE)
const filteredCurators = computed(() => {
  const query = curatorQuery.value.trim().toLowerCase()
  if (!query) return curators.value
  return curators.value.filter(
    (user) =>
      (user.name || '').toLowerCase().includes(query) || user.email.toLowerCase().includes(query),
  )
})
const visibleCurators = computed(() => filteredCurators.value.slice(0, curatorLimit.value))
watch(curatorQuery, () => {
  curatorLimit.value = PAGE_SIZE
})

async function loadAddressList() {
  loading.value = true
  errorMessage.value = ''

  try {
    const response = await fetch(`${API_URL}/api/admin/address-list`, { credentials: 'include' })

    if (response.status === 403) {
      router.replace('/home')
      return
    }

    if (!response.ok) {
      throw new Error('목록을 불러오지 못했습니다.')
    }

    const data = await response.json()
    addressList.value = data.address_list
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
  }
}

async function addAddress() {
  const email = newEmail.value.trim().toLowerCase()
  const hcu = newHcuGeneration.value.trim()
  const jirim = newJirimGeneration.value.trim()

  if (!email || !hcu || !jirim) {
    errorMessage.value = '모든 항목을 입력해주세요.'
    return
  }

  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    errorMessage.value = '올바른 이메일 주소를 입력해주세요.'
    return
  }

  saving.value = true
  errorMessage.value = ''

  try {
    const response = await fetch(`${API_URL}/api/admin/address-list`, {
      method: 'POST',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        email,
        name: newName.value.trim(),
        hcu_generation: hcu,
        jirim_generation: jirim,
      }),
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.error || '추가에 실패했습니다.')
    }

    newEmail.value = ''
    newName.value = ''
    newHcuGeneration.value = ''
    newJirimGeneration.value = ''

    await loadAddressList()
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    saving.value = false
  }
}

async function deleteAddress(id) {
  if (!confirm('정말 이 항목을 삭제하시겠습니까?')) {
    return
  }

  errorMessage.value = ''

  try {
    const response = await fetch(`${API_URL}/api/admin/address-list/${encodeURIComponent(id)}`, {
      method: 'DELETE',
      credentials: 'include',
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.error || '삭제에 실패했습니다.')
    }

    await loadAddressList()
  } catch (error) {
    errorMessage.value = error.message
  }
}

async function loadCurators() {
  try {
    const response = await fetch(`${API_URL}/api/admin/curators`, { credentials: 'include' })
    if (!response.ok) return
    const data = await response.json()
    curators.value = data.users
  } catch {
    curators.value = []
  }
}

async function loadSettings() {
  const response = await fetch(`${API_URL}/api/admin/settings`, { credentials: 'include' })
  if (!response.ok) return
  const data = await response.json()
  recognitionThreshold.value = data.recognition_threshold
  reportTriggerCount.value = data.report_trigger_count
  reportValidRatio.value = data.report_valid_ratio
}

async function saveSettings() {
  const response = await fetch(`${API_URL}/api/admin/settings`, {
    method: 'PUT', credentials: 'include', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ recognition_threshold: recognitionThreshold.value, report_trigger_count: reportTriggerCount.value, report_valid_ratio: reportValidRatio.value }),
  })
  if (!response.ok) errorMessage.value = (await response.json()).error || '설정 저장에 실패했습니다.'
}

async function setCurator(user, enabled) {
  try {
    const response = await fetch(
      `${API_URL}/api/admin/curators/${encodeURIComponent(user.email)}`,
      {
        method: 'PUT',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled }),
      },
    )
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '권한 변경에 실패했습니다.')
    await loadCurators()
  } catch (error) {
    errorMessage.value = error.message
  }
}

onMounted(() => {
  loadAddressList()
  loadCurators()
  loadSettings()
})
</script>

<template>
  <main class="wanjang-page">
    <header class="header">
      <button class="back-button" @click="router.push('/home')">
        <ArrowLeft :size="21" />
      </button>

      <div class="header-title">
        <Shield :size="19" />
        <h1>완장</h1>
      </div>
    </header>

    <section class="content">
      <div class="page-heading">
        <h2>주소록 관리</h2>
        <p>청운지림에 가입할 수 있는 계정을 관리합니다.</p>
      </div>

      <!-- 새 항목 추가 -->
      <section class="add-section">
        <div class="section-title">
          <Plus :size="18" />
          <h3>새 계정 추가</h3>
        </div>

        <form @submit.prevent="addAddress">
          <div class="input-group">
            <label for="email">이메일</label>
            <input
              id="email"
              v-model="newEmail"
              type="email"
              placeholder="example@gmail.com"
              autocomplete="off"
            />
          </div>

          <div class="input-group">
            <label for="name">이름 (선택)</label>
            <input
              id="name"
              v-model="newName"
              type="text"
              placeholder="예: 홍길동"
              autocomplete="off"
            />
          </div>

          <div class="generation-row">
            <div class="input-group">
              <label for="hcu">청운고 기수</label>
              <input id="hcu" v-model="newHcuGeneration" type="text" placeholder="예: 20" />
            </div>

            <div class="input-group">
              <label for="jirim">청운지림 기수</label>
              <input id="jirim" v-model="newJirimGeneration" type="text" placeholder="예: 1" />
            </div>
          </div>

          <button class="add-button" type="submit" :disabled="saving">
            <Plus :size="17" />
            {{ saving ? '추가 중...' : '계정 추가' }}
          </button>
        </form>
      </section>

      <!-- 오류 메시지 -->
      <p v-if="errorMessage" class="error-message">
        {{ errorMessage }}
      </p>

      <!-- 목록 -->
      <section class="list-section">
        <div class="list-heading">
          <div class="section-title">
            <Users :size="18" />
            <h3>등록된 계정</h3>
          </div>

          <span class="count">
            <template v-if="addressQuery.trim()">{{ filteredAddressList.length }} / </template
            >{{ addressList.length }}개
          </span>
        </div>

        <label class="search-box">
          <Search :size="16" />
          <input
            v-model="addressQuery"
            type="search"
            placeholder="이메일로 검색"
            aria-label="등록된 계정 검색"
          />
        </label>

        <div v-if="loading" class="empty-state">목록을 불러오는 중입니다.</div>

        <div v-else-if="addressList.length === 0" class="empty-state">등록된 계정이 없습니다.</div>

        <div v-else-if="filteredAddressList.length === 0" class="empty-state">
          검색 결과가 없습니다.
        </div>

        <div v-else class="account-list">
          <article v-for="account in visibleAddressList" :key="account.id" class="account-card">
            <div class="account-info">
              <strong>{{ account.name || account.email }}</strong>
              <span v-if="account.name" class="account-email">{{ account.email }}</span>

              <div class="generation-info">
                <span>청운고 {{ account.hcu_generation }}기</span>
                <span>청운지림 {{ account.jirim_generation }}기</span>
              </div>
            </div>

            <button class="delete-button" @click="deleteAddress(account.id)" aria-label="계정 삭제">
              <Trash2 :size="18" />
            </button>
          </article>

          <button
            v-if="filteredAddressList.length > visibleAddressList.length"
            class="more-button"
            type="button"
            @click="addressLimit += PAGE_SIZE"
          >
            <ChevronDown :size="16" />
            더보기 ({{ filteredAddressList.length - visibleAddressList.length }}개 남음)
          </button>
        </div>
      </section>

      <!-- 큐레이터 권한 목록 -->
      <section class="list-section">
        <div class="list-heading"><div class="section-title"><Shield :size="18" /><h3>운영 기준</h3></div></div>
        <div class="input-group"><label>일지 미인정 기준 (0~1)</label><input v-model.number="recognitionThreshold" type="number" min="0" max="1" step="0.01" /></div>
        <div class="input-group"><label>큐레이터 심사 시작 신고 수</label><input v-model.number="reportTriggerCount" type="number" min="1" step="1" /></div>
        <div class="input-group"><label>유효 신고 삭제 비율 (0~1)</label><input v-model.number="reportValidRatio" type="number" min="0" max="1" step="0.01" /></div>
        <button class="add-button" type="button" @click="saveSettings">설정 저장</button>
      </section>

      <section class="list-section curator-section">
        <div class="list-heading">
          <div class="section-title">
            <Shield :size="18" />
            <h3>큐레이터 권한</h3>
          </div>
          <span class="count">{{ curators.filter((user) => user.is_curator).length }}명</span>
        </div>

        <label v-if="curators.length > 0" class="search-box">
          <Search :size="16" />
          <input
            v-model="curatorQuery"
            type="search"
            placeholder="이름 또는 이메일로 검색"
            aria-label="큐레이터 후보 검색"
          />
        </label>

        <div v-if="curators.length === 0" class="empty-state">큐레이터 후보가 없습니다.</div>

        <div v-else-if="filteredCurators.length === 0" class="empty-state">
          검색 결과가 없습니다.
        </div>

        <div v-else class="account-list">
          <article v-for="user in visibleCurators" :key="user.user_hash" class="account-card">
            <div class="account-info">
              <strong>{{ user.name || user.email }}</strong>
              <div class="generation-info">
                <span>{{ user.email }}</span>
              </div>
            </div>
            <button
              class="curator-toggle"
              :class="{ active: user.is_curator }"
              @click="setCurator(user, !user.is_curator)"
            >
              {{ user.is_curator ? '권한 해제' : '큐레이터 지정' }}
            </button>
          </article>

          <button
            v-if="filteredCurators.length > visibleCurators.length"
            class="more-button"
            type="button"
            @click="curatorLimit += PAGE_SIZE"
          >
            <ChevronDown :size="16" />
            더보기 ({{ filteredCurators.length - visibleCurators.length }}명 남음)
          </button>
        </div>
      </section>
    </section>
  </main>
</template>

<style scoped>
.wanjang-page {
  min-height: 100dvh;
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.header {
  height: 64px;
  padding: 0 20px;
  display: flex;
  align-items: center;
  gap: 14px;
  background: var(--color-surface);
  border-bottom: var(--border-width) var(--border-style) var(--color-border);
  border-image: var(--topbar-frame);
}

.back-button {
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: var(--color-text);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.back-button:hover {
  background: var(--color-surface-muted);
}

.header-title {
  display: flex;
  align-items: center;
  gap: 9px;
}

.header-title h1 {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
}

.content {
  max-width: 600px;
  margin: 0 auto;
  padding: 30px 20px 60px;
}

.page-heading {
  margin-bottom: 28px;
}

.page-heading h2 {
  margin: 0 0 8px;
  font-size: 22px;
  font-weight: 800;
}

.page-heading p {
  margin: 0;
  font-size: 13px;
  color: var(--color-text-muted);
}

.add-section,
.list-section {
  padding: 20px;
  background: var(--color-surface);
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(12px * var(--radius-scale));
  box-shadow: var(--shadow-surface);
  margin-bottom: 20px;
  border-image: var(--frame);
  background-image: var(--surface-image);
}

.curator-section {
  margin-top: 20px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.section-title h3 {
  margin: 0;
  font-size: 15px;
  font-weight: 700;
}

.add-section form {
  margin-top: 20px;
}

.input-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 16px;
  min-width: 0;
}

.input-group label {
  font-size: 12px;
  font-weight: 700;
  color: var(--color-text-secondary);
}

.input-group input {
  width: 100%;
  height: 44px;
  padding: 0 12px;
  box-sizing: border-box;
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(7px * var(--radius-scale));
  outline: none;
  font-size: 13px;
  background: var(--color-surface);
}

.input-group input:focus {
  border-color: var(--color-border-strong);
}

.generation-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.add-button {
  width: 100%;
  height: 45px;
  margin-top: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: none;
  border-radius: calc(7px * var(--radius-scale));
  background: var(--color-text);
  color: var(--color-surface);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.add-button:disabled {
  opacity: 0.5;
}

.error-message {
  padding: 12px;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-danger-soft);
  color: var(--color-danger);
  font-size: 13px;
}

.list-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.count {
  font-size: 12px;
  color: var(--color-text-subtle);
}

.search-box {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 42px;
  padding: 0 12px;
  margin-bottom: 8px;
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(7px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text-subtle);
}

.search-box:focus-within {
  border-color: var(--color-border-strong);
}

.search-box input {
  flex: 1;
  min-width: 0;
  height: 100%;
  border: none;
  outline: none;
  background: transparent;
  color: var(--color-text);
  font-size: 13px;
}

.more-button {
  width: 100%;
  height: 42px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border: none;
  border-top: var(--border-width) var(--border-style) var(--color-border);
  background: transparent;
  color: var(--color-text-muted);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.more-button:hover {
  color: var(--color-text);
  background: var(--color-surface-muted);
}

.account-list {
  display: flex;
  flex-direction: column;
}

.account-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 16px 0;
  border-top: var(--border-width) var(--border-style) var(--color-border);
}

.account-info {
  min-width: 0;
}

.account-info strong {
  display: block;
  font-size: 13px;
  overflow-wrap: anywhere;
}

.account-email {
  display: block;
  font-size: 11px;
  color: var(--color-text-muted);
  margin-top: 2px;
  overflow-wrap: anywhere;
}

.generation-info {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 8px;
}

.generation-info span {
  padding: 5px 8px;
  border-radius: calc(5px * var(--radius-scale));
  background: var(--color-surface-muted);
  color: var(--color-text-muted);
  font-size: 11px;
}

.delete-button {
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: calc(7px * var(--radius-scale));
  background: transparent;
  color: var(--color-danger);
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.delete-button:hover {
  background: var(--color-danger-soft);
}

.empty-state {
  padding: 35px 10px;
  text-align: center;
  color: var(--color-text-subtle);
  font-size: 13px;
}

.curator-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 16px 0;
  border-top: var(--border-width) var(--border-style) var(--color-border);
}

.curator-info {
  min-width: 0;
}

.curator-info strong {
  display: block;
  font-size: 13px;
  overflow-wrap: anywhere;
}

.status {
  display: inline-block;
  padding: 4px 8px;
  border-radius: calc(4px * var(--radius-scale));
  font-size: 12px;
  font-weight: 500;
}

.status.enabled {
  background: var(--color-success-soft);
  color: var(--color-success);
}

.toggle-button {
  padding: 8px 12px;
  border: none;
  border-radius: calc(4px * var(--radius-scale));
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.toggle-button:hover {
  background: var(--color-primary-hover);
}

.curator-toggle {
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-primary-soft);
  color: var(--color-link);
  padding: 8px 10px;
  cursor: pointer;
  white-space: nowrap;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.curator-toggle.active {
  background: var(--color-danger-soft);
  color: var(--color-danger);
}

@media (max-width: 380px) {
  .generation-row {
    grid-template-columns: 1fr;
    gap: 0;
  }
}
</style>
