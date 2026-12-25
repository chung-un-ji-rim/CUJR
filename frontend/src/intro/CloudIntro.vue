<script setup>
// 기본 테마의 로그인 화면 구름 연출: 구름이 올라와 로고를 덮었다가 아래로 가라앉는다.
// 로그인 버튼을 누르면 cover()로 다시 올라와 화면 전체를 덮는다.
// 그림은 clouds/의 SVG를 같은 이름으로 바꾸면 된다. 한 가지 색으로 그린 그림을 마스크로 써서 테마 색을 입힌다.
import { ref } from 'vue'
import back from './clouds/back.svg'
import mid from './clouds/mid.svg'
import front from './clouds/front.svg'

defineProps({ playing: { type: Boolean, default: true } })
const emit = defineEmits(['done'])

// 뒤 → 앞 순서. 시간은 초, cover(덮을 때)와 rest(가라앉은 뒤)는 구름 윗선의 위치로 0dvh가 화면 맨 위다.
// tint는 구름 색의 진하기(로고 색을 배경에 섞는 비율)
const DURATION = 1.25
const LAYERS = [
  { image: back, delay: 0.3, cover: '0dvh', rest: '74dvh', tint: '34%' },
  { image: mid, delay: 0.38, cover: '6dvh', rest: '80dvh', tint: '22%' },
  { image: front, delay: 0.46, cover: '12dvh', rest: '86dvh', tint: '12%' },
]

// 로그인할 때 화면을 다 덮는 시간(초). 겹마다 LEAVE_STAGGER만큼 늦게 출발한다
const LEAVE_DURATION = 0.6
const LEAVE_STAGGER = 0.07

const leaving = ref(false)

// 구름이 화면을 다 덮으면 끝나는 Promise. 움직임을 끈 기기에서는 기다리지 않는다
function cover() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return Promise.resolve()
  leaving.value = true
  const seconds = LEAVE_DURATION + LEAVE_STAGGER * (LAYERS.length - 1)
  return new Promise((resolve) => setTimeout(resolve, seconds * 1000))
}

// 로그인에 실패했거나 뒤로 가기로 돌아왔을 때 다시 가라앉힌다
function uncover() {
  leaving.value = false
}

defineExpose({ cover, uncover })

const layerStyle = ({ image, delay, cover, rest, tint }, index) => ({
  '--image': `url("${image}")`,
  '--delay': `${delay}s`,
  '--duration': `${DURATION}s`,
  '--cover': cover,
  '--rest': rest,
  '--tint': tint,
  '--leave-duration': `${LEAVE_DURATION}s`,
  '--leave-delay': `${LEAVE_STAGGER * index}s`,
})
</script>

<template>
  <div class="clouds" :class="{ playing, leaving }" aria-hidden="true">
    <div
      v-for="(layer, index) in LAYERS"
      :key="index"
      class="cloud"
      :style="layerStyle(layer, index)"
      @animationend="index === LAYERS.length - 1 && emit('done')"
    ></div>
  </div>
</template>

<style scoped>
.clouds {
  position: fixed;
  inset: 0;
  z-index: 1;
  overflow: hidden;
  pointer-events: none;
}

/* 떠날 때는 버튼까지 덮고, 덮는 동안 다시 누르지 못하게 한다 */
.clouds.leaving {
  z-index: 3;
  pointer-events: auto;
}

.cloud {
  position: absolute;
  inset: 0 0 auto;
  height: 140dvh; /* 화면 위로 올려도 밑이 비지 않게 더 길다 */
  background: color-mix(in srgb, var(--color-logo) var(--tint), var(--color-surface));
  /* 위쪽은 구름 그림, 그 아래는 빈틈없이 채운다 */
  --cloud-mask:
    var(--image) center top / auto 100dvh repeat-x,
    linear-gradient(#000 0 0) center bottom / 100% 45dvh no-repeat;
  -webkit-mask: var(--cloud-mask);
  mask: var(--cloud-mask);
  transform: translateY(var(--rest));
  transition: transform var(--leave-duration) cubic-bezier(0.45, 0, 0.25, 1);
}

.leaving .cloud {
  transform: translateY(-32dvh);
  transition-delay: var(--leave-delay);
}

.playing .cloud {
  animation: cloud-rise var(--duration) var(--delay) backwards;
}

@keyframes cloud-rise {
  0% {
    transform: translateY(102dvh);
    animation-timing-function: cubic-bezier(0.2, 0.7, 0.3, 1);
  }
  48% {
    transform: translateY(var(--cover));
  }
  58% {
    transform: translateY(var(--cover));
    animation-timing-function: cubic-bezier(0.45, 0, 0.2, 1);
  }
}

@media (prefers-reduced-motion: reduce) {
  .playing .cloud {
    animation: none;
  }
}
</style>
