<script setup>
// 기본 테마의 로그인 화면 구름 연출: 구름이 올라와 로고를 덮었다가 아래로 가라앉는다.
// 로그인 버튼을 누르면 cover()로 다시 올라와 화면 전체를 덮는다.
// 그림은 clouds/의 SVG를 같은 이름으로 바꾸면 된다. 색은 테마에 맞춰 칠하므로 그림에는 색(fill)을 넣지 않는다.
// 그림은 좌우가 이어지는 1600x900 크기여야 한다. 넓은 화면에서는 옆으로 이어 붙인다.
import { ref } from 'vue'
import back from './clouds/back.svg?raw'
import mid from './clouds/mid.svg?raw'
import front from './clouds/front.svg?raw'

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
const LEAVE_DURATION = 0.75
const LEAVE_STAGGER = 0.07
const LEAVE_HOLD = 0.12 // 다 덮은 모습을 잠깐 보여준다
const TILES = 3

// 움직임 줄이기를 켠 기기에서는 움직이는 대신 제자리에서 이 시간(초) 동안 짙어지며 덮는다.
// 맨 뒤 구름이 화면을 다 채우고, 앞 구름은 모양이 보이도록 낮게 둔다
const FADE_DURATION = 0.4
const FADE_TOPS = ['-32dvh', '10dvh', '42dvh']

const leaving = ref(false) // 올라와 덮는 중
const fading = ref(false) // 제자리에서 짙어지며 덮는 중
let handleCovered = null

// 구름이 화면을 다 덮으면 끝나는 Promise
function cover() {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (reduced) fading.value = true
  else leaving.value = true
  return new Promise((resolve) => {
    // 느린 휴대폰에서도 중간에 끊기지 않게, 시간이 아니라 구름이 멈춘 것을 보고 끝낸다
    handleCovered = () => setTimeout(resolve, LEAVE_HOLD * 1000)
    setTimeout(resolve, 3000) // 끝났다는 신호가 오지 않아도 로그인은 되게 한다
  })
}

// 로그인에 실패했거나 뒤로 가기로 돌아왔을 때 다시 가라앉힌다
function uncover() {
  leaving.value = false
  fading.value = false
  handleCovered = null
}

function finishCover() {
  handleCovered?.()
  handleCovered = null
}

function handleTransitionEnd(index) {
  if (leaving.value && index === LAYERS.length - 1) finishCover()
}

defineExpose({ cover, uncover })

const layerStyle = ({ delay, cover, rest, tint }, index) => ({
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
  <div class="clouds" :class="{ playing, leaving, covering: leaving || fading }" aria-hidden="true">
    <div
      v-for="(layer, index) in LAYERS"
      :key="index"
      class="cloud"
      :style="layerStyle(layer, index)"
      @animationend="index === LAYERS.length - 1 && emit('done')"
      @transitionend="handleTransitionEnd(index)"
    >
      <!-- 저장소에 있는 그림만 넣는다 -->
      <div v-for="tile in TILES" :key="tile" class="tile" v-html="layer.image"></div>
    </div>

    <div
      v-if="fading"
      class="fade"
      :style="{ '--fade-duration': `${FADE_DURATION}s` }"
      @animationend="finishCover"
    >
      <div
        v-for="(layer, index) in LAYERS"
        :key="index"
        class="cloud"
        :style="layerStyle({ ...layer, rest: FADE_TOPS[index] }, index)"
      >
        <div v-for="tile in TILES" :key="tile" class="tile" v-html="layer.image"></div>
      </div>
    </div>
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
.clouds.covering {
  z-index: 3;
  pointer-events: auto;
}

.cloud {
  position: absolute;
  inset: 0 0 auto;
  height: 140dvh; /* 화면 위로 올려도 밑이 비지 않게 더 길다 */
  display: flex;
  justify-content: center;
  overflow: hidden;
  /* 마스크 대신 색칠한 그림을 통째로 움직여야 휴대폰에서 끊기지 않는다 */
  will-change: transform;
  --cloud-color: color-mix(in srgb, var(--color-logo) var(--tint), var(--color-surface));
  /* 그림(100dvh) 아래를 빈틈없이 채운다 */
  background: linear-gradient(var(--cloud-color) 0 0) center bottom / 100% 45dvh no-repeat;
  transform: translateY(var(--rest));
  transition: transform var(--leave-duration) cubic-bezier(0.45, 0, 0.25, 1);
}

.tile {
  flex: none;
  width: calc(100dvh * 1600 / 900);
  height: 100dvh;
  margin: 0 -0.5px; /* 이어 붙인 자리에 실금이 보이지 않게 */
}

.tile :deep(svg) {
  display: block;
  width: 100%;
  height: 100%;
  fill: var(--cloud-color);
}

.fade {
  position: absolute;
  inset: 0;
  animation: cloud-fade var(--fade-duration) ease-out;
}

@keyframes cloud-fade {
  from {
    opacity: 0;
  }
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
