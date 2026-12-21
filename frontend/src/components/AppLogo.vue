<script setup>
// 청운지림 손글씨 로고
// 이미지를 마스크로 써서 테마 색(--color-logo)으로 칠한다: 라이트는 원본 남색, 다크는 밝은 파랑
import logoUrl from '../assets/logo.png'

defineProps({
  height: { type: String, default: '40px' },
})
</script>

<template>
  <span
    class="app-logo"
    role="img"
    aria-label="청운지림"
    :style="{ height, '--logo-url': `url(${logoUrl})` }"
  ></span>
</template>

<style scoped>
.app-logo {
  display: inline-block;
  aspect-ratio: 1261 / 673;
  vertical-align: middle;
  background-color: var(--color-logo);
  -webkit-mask: var(--logo-url) center / contain no-repeat;
  mask: var(--logo-url) center / contain no-repeat;
}
</style>
