<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

import EmailVerificationNotice from '@/features/auth/components/EmailVerificationNotice.vue'
import { useSessionStore } from '@/features/auth/model/session'

const session = useSessionStore()
const currentRoute = useRoute()

function isSectionActive(name: string): boolean {
  if (currentRoute.name === name) return true
  return name === 'admin-users' && currentRoute.name === 'admin-user-details'
}

const sections = computed(() => {
  const items = [
    { name: 'account', label: 'Обзор', icon: 'i-lucide-layout-dashboard' },
    { name: 'profile', label: 'Профиль', icon: 'i-lucide-user-round' },
    { name: 'security', label: 'Безопасность', icon: 'i-lucide-shield-check' },
    { name: 'notification-settings', label: 'Уведомления', icon: 'i-lucide-bell-ring' },
    { name: 'notification-history', label: 'История', icon: 'i-lucide-history' },
  ]

  if (session.isAdmin) {
    items.push({ name: 'admin-users', label: 'Пользователи', icon: 'i-lucide-users-round' })
  }
  return items
})
</script>

<template>
  <div class="grid gap-6 lg:grid-cols-[14.5rem_minmax(0,1fr)] lg:items-start">
    <aside class="lg:sticky lg:top-24">
      <nav
        class="flex gap-1 overflow-x-auto rounded-2xl border border-default bg-default/80 p-1.5 shadow-xs backdrop-blur lg:flex-col lg:overflow-visible"
        aria-label="Разделы личного кабинета"
      >
        <RouterLink
          v-for="item in sections"
          :key="item.name"
          :to="{ name: item.name }"
          class="flex shrink-0 items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-semibold no-underline transition-colors hover:bg-elevated hover:text-highlighted"
          :class="isSectionActive(item.name) ? 'bg-primary/10 text-primary' : 'text-muted'"
        >
          <UIcon :name="item.icon" class="size-4.5 shrink-0" />
          {{ item.label }}
        </RouterLink>
      </nav>
    </aside>

    <section class="min-w-0 space-y-5">
      <EmailVerificationNotice />
      <RouterView v-slot="{ Component, route }">
        <Transition name="page" mode="out-in">
          <component :is="Component" :key="route.path" />
        </Transition>
      </RouterView>
    </section>
  </div>
</template>
