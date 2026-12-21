<script setup>
// 제목 앞에 붙는 글 유형 표시: [정보] 제목
defineProps({ type: { type: String, default: '' } })
</script>

<template>
  <span v-if="type" class="post-type">[{{ type }}]</span>
</template>

<style scoped>
.post-type {
  margin-right: 0.3em;
  color: var(--color-link);
  font-weight: inherit;
  white-space: nowrap;
}
</style>
