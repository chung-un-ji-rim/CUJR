import { createRouter, createWebHistory } from 'vue-router'

import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import AccountView from '../views/AccountView.vue'
import WanjangView from '../views/WanjangView.vue'
import PostView from '../views/PostView.vue'
// 편집기(Tiptap)가 커서 글쓰기 화면은 열 때 불러온다
const PostWriteView = () => import('../views/PostWriteView.vue')
import CuratorView from '../views/CuratorView.vue'
import MyView from '../views/MyView.vue'
import ProfileView from '../views/ProfileView.vue'
import InventoryView from '../views/InventoryView.vue'

const routes = [
  {
    path: '/',
    name: 'login',
    component: LoginView,
  },
  {
    path: '/home',
    name: 'home',
    component: HomeView,
  },
  {
    path: '/account',
    name: 'account',
    component: AccountView,
  },
  {
    path: '/wanjang',
    name: 'wanjang',
    component: WanjangView,
  },
  {
    path: '/post/write',
    name: 'post-write',
    component: PostWriteView,
  },
  {
    path: '/post/:id/edit',
    name: 'post-edit',
    component: PostWriteView,
  },
  {
    path: '/post/:id',
    name: 'post-detail',
    component: PostView,
  },
  {
    path: '/curator',
    name: 'curator',
    component: CuratorView,
  },
  {
    path: '/my',
    name: 'my',
    component: MyView,
  },
  {
    path: '/inventory',
    name: 'inventory',
    component: InventoryView,
  },
  {
    path: '/profile/:profileSlug',
    name: 'profile',
    component: ProfileView,
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
