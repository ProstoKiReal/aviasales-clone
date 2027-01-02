<script setup lang="ts">
import { computed } from 'vue'

import { useNotificationSettingsQuery } from '@/entities/notification/queries'
import { useProfileQuery } from '@/entities/user/queries'
import { useSessionStore } from '@/features/auth/model/session'
import { getInitials } from '@/shared/utils/format'
import PageHeading from '@/shared/ui/PageHeading.vue'

const session = useSessionStore()
const user = computed(() => session.user)
const settingsQuery = useNotificationSettingsQuery()
const profileQuery = useProfileQuery(computed(() => Boolean(user.value)))
const profile = computed(() => profileQuery.data.value)
const displayName = computed(() => profile.value?.username ?? user.value?.username ?? '')

const settings = computed(() => settingsQuery.data.value)

const settingsSummary = computed(() => {
  if (settingsQuery.isPending.value) return 'Загружаем настройки…'
  if (settingsQuery.isError.value || !settings.value) return 'Настройки временно недоступны'
  const channels: string[] = []
  if (settings.value.email_enabled) channels.push('Email')
  if (settings.value.telegram_enabled && settings.value.telegram_linked) channels.push('Telegram')
  return channels.length > 0 ? channels.join(' и ') : 'Все каналы выключены'
})
</script>

<template>
  <div v-if="user">
    <PageHeading
      eyebrow="Личный кабинет"
      :title="`Здравствуйте, ${displayName}!`"
      description="Здесь собраны данные профиля, безопасность входа и настройки уведомлений."
    />

    <section
      class="relative overflow-hidden rounded-3xl border border-default bg-default p-6 shadow-card sm:p-7"
    >
      <div
        class="pointer-events-none absolute -right-20 -top-24 size-64 rounded-full bg-primary/10 blur-3xl"
        aria-hidden="true"
      />
      <div class="relative flex flex-col gap-5 sm:flex-row sm:items-center">
        <UAvatar
          :src="profile?.avatar_url ?? undefined"
          :text="getInitials(displayName)"
          size="3xl"
          class="bg-gradient-to-br from-brand-600 to-sky-400 text-xl font-extrabold text-white"
        />
        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-2.5">
            <h2
              class="truncate text-xl font-extrabold tracking-[-0.03em] text-highlighted sm:text-2xl"
            >
              {{ displayName }}
            </h2>
            <UBadge :color="session.isAdmin ? 'primary' : 'neutral'" variant="subtle" size="sm">
              {{ session.isAdmin ? 'Администратор' : 'Путешественник' }}
            </UBadge>
            <UBadge
              :color="user.email_verified ? 'success' : 'warning'"
              variant="subtle"
              size="sm"
              :icon="user.email_verified ? 'i-lucide-badge-check' : 'i-lucide-mail-warning'"
            >
              {{ user.email_verified ? 'Почта подтверждена' : 'Почта не подтверждена' }}
            </UBadge>
          </div>
          <p class="mt-1.5 break-all text-sm text-muted">{{ user.email }}</p>
          <p v-if="profile?.bio" class="mt-2 max-w-xl text-sm leading-6 text-toned">
            {{ profile.bio }}
          </p>
          <p class="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted">
            <template v-if="profile?.location">
              <UIcon name="i-lucide-map-pin" class="size-3.5 shrink-0" />
              {{ profile.location }}
            </template>
            <span v-if="profile?.location" class="text-muted/50" aria-hidden="true">·</span>
            <UIcon name="i-lucide-fingerprint" class="size-3.5 shrink-0" />
            ID аккаунта: <span class="font-mono text-toned">{{ user.id }}</span>
          </p>
        </div>
        <UButton
          :to="{ name: 'profile' }"
          color="neutral"
          variant="subtle"
          trailing-icon="i-lucide-arrow-up-right"
        >
          Редактировать профиль
        </UButton>
      </div>
    </section>

    <div class="mt-5 grid gap-5 md:grid-cols-2">
      <RouterLink
        :to="{ name: 'security' }"
        class="group flex flex-col rounded-2xl border border-default bg-default p-5 no-underline shadow-xs transition duration-200 hover:-translate-y-0.5 hover:border-primary/30 hover:shadow-card sm:p-6"
      >
        <div class="flex items-start justify-between gap-3">
          <span class="grid size-11 place-items-center rounded-2xl bg-primary/10 text-primary">
            <UIcon name="i-lucide-shield-check" class="size-5.5" />
          </span>
          <UIcon
            name="i-lucide-arrow-up-right"
            class="size-5 text-muted transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-primary"
          />
        </div>
        <h3 class="mt-4 text-base font-bold text-highlighted">Безопасность</h3>
        <p class="mt-1.5 flex-1 text-sm leading-6 text-muted">
          Смените пароль и завершите текущую сессию, если хотите войти заново.
        </p>
        <span class="mt-4 text-sm font-semibold text-primary">Сменить пароль</span>
      </RouterLink>

      <RouterLink
        :to="{ name: 'notification-settings' }"
        class="group flex flex-col rounded-2xl border border-default bg-default p-5 no-underline shadow-xs transition duration-200 hover:-translate-y-0.5 hover:border-primary/30 hover:shadow-card sm:p-6"
      >
        <div class="flex items-start justify-between gap-3">
          <span
            class="grid size-11 place-items-center rounded-2xl bg-sun-400/20 text-sun-700 dark:text-sun-300"
          >
            <UIcon name="i-lucide-bell-ring" class="size-5.5" />
          </span>
          <UIcon
            name="i-lucide-arrow-up-right"
            class="size-5 text-muted transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-primary"
          />
        </div>
        <h3 class="mt-4 text-base font-bold text-highlighted">Уведомления</h3>
        <p class="mt-1.5 flex-1 text-sm leading-6 text-muted">
          {{
            settings
              ? settings.telegram_linked
                ? 'Telegram привязан — выбирайте удобные каналы и категории.'
                : 'Подключите Telegram или оставьте уведомления на почте.'
              : 'Настройте каналы доставки и привяжите Telegram.'
          }}
        </p>
        <div class="mt-4 flex flex-wrap items-center gap-2">
          <UBadge color="neutral" variant="subtle" size="sm">{{ settingsSummary }}</UBadge>
          <UBadge
            v-if="settings"
            :color="settings.telegram_linked ? 'success' : 'neutral'"
            variant="subtle"
            size="sm"
          >
            Telegram {{ settings.telegram_linked ? 'привязан' : 'не привязан' }}
          </UBadge>
        </div>
      </RouterLink>

      <RouterLink
        :to="{ name: 'profile' }"
        class="group flex flex-col rounded-2xl border border-default bg-default p-5 no-underline shadow-xs transition duration-200 hover:-translate-y-0.5 hover:border-primary/30 hover:shadow-card sm:p-6"
      >
        <div class="flex items-start justify-between gap-3">
          <span class="grid size-11 place-items-center rounded-2xl bg-success/10 text-success">
            <UIcon name="i-lucide-user-round" class="size-5.5" />
          </span>
          <UIcon
            name="i-lucide-arrow-up-right"
            class="size-5 text-muted transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-primary"
          />
        </div>
        <h3 class="mt-4 text-base font-bold text-highlighted">Профиль</h3>
        <p class="mt-1.5 flex-1 text-sm leading-6 text-muted">
          Имя пользователя отображается в кабинете. Email используется для входа и уведомлений.
        </p>
        <span class="mt-4 text-sm font-semibold text-primary">Открыть профиль</span>
      </RouterLink>

      <RouterLink
        :to="{ name: 'notification-history' }"
        class="group flex flex-col rounded-2xl border border-default bg-default p-5 no-underline shadow-xs transition duration-200 hover:-translate-y-0.5 hover:border-primary/30 hover:shadow-card sm:p-6"
      >
        <div class="flex items-start justify-between gap-3">
          <span
            class="grid size-11 place-items-center rounded-2xl bg-elevated text-toned ring-1 ring-default"
          >
            <UIcon name="i-lucide-history" class="size-5.5" />
          </span>
          <UIcon
            name="i-lucide-arrow-up-right"
            class="size-5 text-muted transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-primary"
          />
        </div>
        <h3 class="mt-4 text-base font-bold text-highlighted">История уведомлений</h3>
        <p class="mt-1.5 flex-1 text-sm leading-6 text-muted">
          Проверьте, когда и по какому каналу сервис отправлял письма и сообщения.
        </p>
        <span class="mt-4 text-sm font-semibold text-primary">Смотреть историю</span>
      </RouterLink>
    </div>

    <RouterLink
      v-if="session.isAdmin"
      :to="{ name: 'admin-users' }"
      class="group mt-5 flex flex-col gap-4 rounded-2xl border border-primary/20 bg-primary/5 p-5 no-underline transition-colors hover:border-primary/40 sm:flex-row sm:items-center sm:justify-between sm:p-6"
    >
      <div class="flex items-center gap-4">
        <span class="grid size-11 shrink-0 place-items-center rounded-2xl bg-primary text-white">
          <UIcon name="i-lucide-users-round" class="size-5.5" />
        </span>
        <div>
          <h3 class="text-base font-bold text-highlighted">Администрирование пользователей</h3>
          <p class="mt-1 text-sm leading-6 text-muted">
            Просмотр списка аккаунтов и карточек пользователей.
          </p>
        </div>
      </div>
      <span class="inline-flex items-center gap-1.5 text-sm font-semibold text-primary">
        Открыть раздел
        <UIcon
          name="i-lucide-arrow-right"
          class="size-4 transition-transform group-hover:translate-x-0.5"
        />
      </span>
    </RouterLink>
  </div>
</template>
