import './install' // 설치 이벤트를 놓치지 않게 가장 먼저
import './assets/theme.css'
import './assets/fonts.css'
import { getFont, loadFont } from './theme'

// 저장된 글꼴이 있으면 그 글꼴 CSS만 불러온다 (기본 글꼴 사용자는 아무것도 받지 않음)
loadFont(getFont())
import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
