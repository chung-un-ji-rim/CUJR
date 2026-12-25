<script setup>
import { ref } from 'vue'
import { Download } from 'lucide-vue-next'
import { isInstalled, installPrompt, isIOS, isInAppBrowser, promptInstall } from '../install'

const showGuide = ref(false)

async function install() {
  // 브라우저가 설치 창을 지원하면 바로 띄우고, 아니면 직접 설치하는 방법을 보여준다
  if (installPrompt.value && (await promptInstall())) return
  showGuide.value = !showGuide.value
}
</script>

<template>
  <div v-if="!isInstalled" class="install">
    <button type="button" class="install-button" @click="install">
      <Download :size="17" />
      앱으로 설치하기
    </button>

    <p v-if="showGuide" class="install-guide">
      <template v-if="isInAppBrowser">
        이 화면(앱 안 브라우저)에서는 설치할 수 없어요. 오른쪽 위 메뉴에서
        <strong>다른 브라우저로 열기</strong>를 누른 뒤 다시 시도해주세요.
      </template>
      <template v-else-if="isIOS">
        Safari 아래쪽의 <strong>공유 버튼</strong>을 누르고 <strong>홈 화면에 추가</strong>를
        선택하세요.
      </template>
      <template v-else>
        브라우저 메뉴(⋮)에서 <strong>앱 설치</strong> 또는 <strong>홈 화면에 추가</strong>를
        선택하세요. 보이지 않으면 Chrome이나 삼성 인터넷으로 열어주세요.
      </template>
    </p>
  </div>
</template>

<style scoped>
.install {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.install-button {
  width: 100%;
  height: 46px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  border-image: var(--small-button-frame);
}

.install-button:hover {
  background: var(--color-surface-muted);
}

.install-guide {
  margin: 0;
  padding: 12px;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-surface-muted);
  color: var(--color-text-muted);
  font-size: 13px;
  line-height: 1.6;
}

.install-guide strong {
  color: var(--color-text);
}
</style>
