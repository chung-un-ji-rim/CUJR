<script setup>
// 스킨 미리보기. data-skin을 붙인 요소 안에서만 그 스킨이 적용된다.
// 이미지 스킨까지 보이려면 쓰는 화면에서 loadAllSkinImages()를 불러야 한다.
defineProps({
  skin: { type: String, required: true },
  large: { type: Boolean, default: false },
})
</script>

<template>
  <span class="skin-preview" :class="{ large }" :data-skin="skin" aria-hidden="true">
    <span class="sample-card">
      <span class="sample-avatar"></span>
      <span class="sample-lines"><span></span><span></span></span>
    </span>
    <span class="sample-button">{{ large ? '글쓰기' : '' }}</span>
  </span>
</template>

<style scoped>
.skin-preview {
  --unit: 1px;
  display: flex;
  flex-direction: column;
  gap: calc(8px + 4 * var(--unit));
  box-sizing: border-box;
  width: 100%;
  padding: calc(12 * var(--unit));
  border-radius: calc(10px * var(--radius-scale));
  background: var(--color-bg) var(--bg-image);
  color: var(--color-text);
}

.skin-preview.large {
  --unit: 1.8px;
  box-shadow: 0 0 0 1px var(--color-border-strong);
}

.sample-card {
  display: flex;
  align-items: center;
  gap: calc(9 * var(--unit));
  padding: calc(12 * var(--unit));
  border: var(--border-width) var(--border-style) var(--color-border);
  border-radius: calc(12px * var(--radius-scale));
  background: var(--color-surface);
  box-shadow: var(--shadow-surface);
  border-image: var(--frame);
  border-image-width: calc(var(--frame-size) * 0.6); /* 작은 미리보기에 맞춤 */
  background-image: var(--surface-image);
}

.large .sample-card {
  border-image-width: var(--frame-size);
}

.sample-avatar {
  --size: calc(20 * var(--unit));
  flex: none;
  width: var(--size);
  height: var(--size);
  border: 0 solid;
  border-radius: var(--radius-avatar);
  background: var(--color-primary-soft-border);
  border-image: var(--avatar-image) 33.34% fill / 33.34% / calc(var(--size) * var(--avatar-outset))
    stretch;
  box-shadow: 0 0 0 calc(var(--size) * var(--avatar-outset)) transparent;
}

.sample-lines {
  display: grid;
  flex: 1;
  gap: calc(5 * var(--unit));
}

.sample-lines span {
  height: calc(5 * var(--unit));
  background: var(--color-text);
}

.sample-lines span + span {
  width: 65%;
  background: var(--color-text-subtle);
}

.sample-button {
  align-self: flex-end;
  display: grid;
  place-items: center;
  min-width: 40px;
  height: calc(20 * var(--unit));
  border: 0 solid;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: 13px;
  font-weight: 700;
  border-image: var(--button-frame);
}

.large .sample-button {
  padding: 0 16px;
}
</style>
