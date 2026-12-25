import './install' // 설치 이벤트를 놓치지 않게 가장 먼저
import './assets/theme.css'
import './skins' // 기본 값을 덮어쓰므로 theme.css 다음에
import './assets/fonts.css'
import { getFont, getSkin, loadFont, syncBrowserColor } from './theme'
import { loadSkinImages } from './skins/images'

// 저장된 글꼴이 있으면 그 글꼴 CSS만 불러온다 (기본 글꼴 사용자는 아무것도 받지 않음)
loadFont(getFont())
loadSkinImages(getSkin())
syncBrowserColor()
import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
