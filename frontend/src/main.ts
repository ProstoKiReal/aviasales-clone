import '@fontsource-variable/manrope'
import './assets/css/main.css'

import ui from '@nuxt/ui/vue-plugin'
import { VueQueryPlugin } from '@tanstack/vue-query'
import { createPinia } from 'pinia'
import { createApp } from 'vue'

import App from './App.vue'
import { router } from './app/router'
import { useSessionStore } from './features/auth/model/session'
import { setSessionExpiredHandler, startBackgroundSessionRefresh } from './shared/api/http'
import { queryClient } from './shared/api/query-client'
import { onAuthBroadcast } from './shared/utils/auth-broadcast'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(VueQueryPlugin, { queryClient })
app.use(ui)
app.use(router)

const session = useSessionStore(pinia)

startBackgroundSessionRefresh(() => session.isAuthenticated)

setSessionExpiredHandler(() => {
  const route = router.currentRoute.value
  const wasAuthenticated = session.isAuthenticated
  session.handleSessionExpired()

  if (wasAuthenticated && route.meta.requiresAuth) {
    void router.replace({
      name: 'login',
      query: { redirect: route.fullPath, reason: 'session-expired' },
    })
  }
})

onAuthBroadcast(async (message) => {
  if (message === 'logout') {
    const route = router.currentRoute.value
    const wasAuthenticated = session.isAuthenticated
    session.clearSession()
    if (wasAuthenticated && route.meta.requiresAuth) {
      void router.replace({ name: 'login', query: { redirect: route.fullPath } })
    }
  }

  if (message === 'login') {
    const restored = await session.refreshUser()
    const route = router.currentRoute.value
    if (restored && route.meta.guestOnly) {
      void router.replace({ name: 'account' })
    }
  }
})

await router.isReady()
app.mount('#app')
