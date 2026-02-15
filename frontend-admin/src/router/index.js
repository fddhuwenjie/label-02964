import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'Home', component: () => import('../views/Home.vue') },
  { path: '/history', name: 'History', component: () => import('../views/History.vue') },
  { path: '/predict', name: 'Predict', component: () => import('../views/Predict.vue') }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
