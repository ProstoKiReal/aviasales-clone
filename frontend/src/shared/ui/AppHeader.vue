<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'
import { useToast } from '@nuxt/ui/composables'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import { profileKeys, useProfileQuery } from '@/entities/user/queries'
import { useSessionStore } from '@/features/auth/model/session'
import { getErrorMessage } from '@/shared/api/errors'
import { getInitials } from '@/shared/utils/format'
import AppLogo from './AppLogo.vue'
import ThemeToggle from './ThemeToggle.vue'

const session = useSessionStore()
const router = useRouter()
const toast = useToast()
const queryClient = useQueryClient()
const loggingOut = ref(false)

const user = computed(() => session.user)
const profileQuery = useProfileQuery(computed(() => Boolean(user.value)))
const avatarUrl = computed(() => profileQuery.data.value?.avatar_url ?? undefined)
const displayName = computed(() => profileQuery.data.value?.username ?? user.value?.username ?? '')
const menuItems = computed<DropdownMenuItem[][]>(() => {
  if (!user.value) return []

  return [
    [
      {
        type: 'label',
        label: displayName.value,
        avatar: avatarUrl.value
          ? { src: avatarUrl.value }
          : { text: getInitials(displayName.value) },
      },
    ],
    [
      {
        label: 'Профиль',
        icon: 'i-lucide-user-round',
        to: { name: 'profile' },
      },
      {
        label: 'Безопасность',
        icon: 'i-lucide-shield-check',
        to: { name: 'security' },
      },
      {
        label: 'Уведомления',
        icon: 'i-lucide-bell',
        to: { name: 'notification-settings' },
      },
    ],
    [
      {
        label: loggingOut.value ? 'Выходим…' : 'Выйти',
        icon: 'i-lucide-log-out',
        color: 'error',
        disabled: loggingOut.value,
        onSelect: (event: Event) => {
          event.preventDefault()
          void handleLogout()
        },
      },
    ],
  ]
})

async function handleLogout(): Promise<void> {
  if (loggingOut.value) return
  loggingOut.value = true
  try {
    await session.logout()
    queryClient.removeQueries({ queryKey: profileKeys.all })
    await router.push({ name: 'login' })
  } catch (error) {
    toast.add({
      title: 'Не удалось выйти',
      description: getErrorMessage(error),
      color: 'error',
      icon: 'i-lucide-circle-alert',
    })
  } finally {
    loggingOut.value = false
  }
}
</script>

<template>
  <header
    class="sticky top-0 z-40 border-b border-default/80 bg-default/85 backdrop-blur-xl supports-[backdrop-filter]:bg-default/70"
  >
    <div class="page-shell flex h-16 items-center justify-between gap-4">
      <div class="flex min-w-0 items-center gap-6 lg:gap-8">
        <AppLogo />
        <nav v-if="user" class="hidden items-center gap-1 sm:flex" aria-label="Основная навигация">
          <RouterLink
            :to="{ name: 'account' }"
            class="rounded-lg px-3 py-2 text-sm font-semibold text-muted no-underline transition-colors hover:bg-elevated hover:text-highlighted"
            active-class="!bg-primary/10 !text-primary"
          >
            Кабинет
          </RouterLink>
          <RouterLink
            v-if="session.isAdmin"
            :to="{ name: 'admin-users' }"
            class="rounded-lg px-3 py-2 text-sm font-semibold text-muted no-underline transition-colors hover:bg-elevated hover:text-highlighted"
            active-class="!bg-primary/10 !text-primary"
          >
            Пользователи
          </RouterLink>
        </nav>
      </div>

      <div class="flex items-center gap-1.5 sm:gap-2">
        <ThemeToggle />
        <UDropdownMenu v-if="user" :items="menuItems" :content="{ align: 'end', sideOffset: 10 }">
          <button
            type="button"
            class="flex items-center gap-2 rounded-xl p-1 pr-2 text-left transition-colors hover:bg-elevated focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            :aria-label="`Меню пользователя ${displayName}`"
          >
            <UAvatar
              :src="avatarUrl"
              :text="getInitials(displayName)"
              size="md"
              class="bg-primary/10 font-bold text-primary"
            />
            <span class="hidden max-w-36 truncate text-sm font-semibold text-highlighted md:block">
              {{ displayName }}
            </span>
            <UIcon name="i-lucide-chevron-down" class="hidden size-4 text-muted md:block" />
          </button>
        </UDropdownMenu>
      </div>
    </div>
  </header>
</template>
