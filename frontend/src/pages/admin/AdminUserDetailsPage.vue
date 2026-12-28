<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

import { useUserQuery } from '@/entities/user/queries'
import { useSessionStore } from '@/features/auth/model/session'
import { normalizeApiError } from '@/shared/api/errors'
import { getInitials } from '@/shared/utils/format'
import PageHeading from '@/shared/ui/PageHeading.vue'
import StatePanel from '@/shared/ui/StatePanel.vue'

const route = useRoute()
const session = useSessionStore()

const userId = computed(() => String(route.params.id ?? ''))
const userQuery = useUserQuery(
  userId,
  computed(() => session.isAdmin),
)
const user = computed(() => userQuery.data.value)

const errorTitle = computed(() => {
  const status = normalizeApiError(userQuery.error.value).status
  if (status === 404) return 'Пользователь не найден'
  if (status === 422 || status === 400) return 'Некорректный идентификатор пользователя'
  return 'Не удалось загрузить пользователя'
})
</script>

<template>
  <div>
    <div class="mb-4">
      <UButton
        :to="{ name: 'admin-users' }"
        color="neutral"
        variant="link"
        icon="i-lucide-arrow-left"
        class="-ml-2"
      >
        К списку пользователей
      </UButton>
    </div>

    <PageHeading
      eyebrow="Администрирование"
      :title="user?.username ?? 'Карточка пользователя'"
      :description="
        user
          ? 'Публичные данные аккаунта и технический идентификатор.'
          : 'Загружаем данные аккаунта.'
      "
    >
      <template #actions>
        <UButton
          v-if="user"
          color="neutral"
          variant="subtle"
          icon="i-lucide-refresh-cw"
          :loading="userQuery.isFetching.value"
          @click="userQuery.refetch()"
        >
          Обновить
        </UButton>
      </template>
    </PageHeading>

    <section
      v-if="userQuery.isPending.value"
      class="rounded-2xl border border-default bg-default p-6 shadow-xs"
      aria-busy="true"
    >
      <div class="flex items-center gap-4">
        <USkeleton class="size-16 rounded-full" />
        <div class="space-y-2">
          <USkeleton class="h-6 w-48" />
          <USkeleton class="h-4 w-64 max-w-full" />
        </div>
      </div>
      <div class="mt-7 grid gap-4 border-t border-default pt-6 sm:grid-cols-2">
        <USkeleton v-for="index in 4" :key="index" class="h-16 w-full rounded-xl" />
      </div>
    </section>

    <section
      v-else-if="userQuery.isError.value"
      class="rounded-2xl border border-default bg-default shadow-xs"
    >
      <StatePanel
        icon="i-lucide-user-x"
        tone="error"
        :title="errorTitle"
        :description="normalizeApiError(userQuery.error.value).message"
      >
        <UButton :to="{ name: 'admin-users' }" icon="i-lucide-arrow-left">К списку</UButton>
        <UButton
          v-if="normalizeApiError(userQuery.error.value).status !== 404"
          color="neutral"
          variant="subtle"
          icon="i-lucide-refresh-cw"
          @click="userQuery.refetch()"
        >
          Повторить
        </UButton>
      </StatePanel>
    </section>

    <template v-else-if="user">
      <section class="rounded-2xl border border-default bg-default p-6 shadow-xs sm:p-7">
        <div class="flex flex-col gap-4 sm:flex-row sm:items-center">
          <UAvatar
            :text="getInitials(user.username)"
            size="3xl"
            class="bg-gradient-to-br from-brand-600 to-sky-400 text-xl font-extrabold text-white"
          />
          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-center gap-2.5">
              <h2 class="truncate text-xl font-extrabold tracking-[-0.03em] text-highlighted">
                {{ user.username }}
              </h2>
              <UBadge :color="user.role === 'admin' ? 'primary' : 'neutral'" variant="subtle">
                {{ user.role === 'admin' ? 'Администратор' : 'Пользователь' }}
              </UBadge>
            </div>
            <p class="mt-1 break-all text-sm text-muted">{{ user.email }}</p>
          </div>
        </div>

        <dl class="mt-7 grid gap-4 border-t border-default pt-6 sm:grid-cols-2">
          <div class="rounded-xl border border-default bg-elevated/40 p-4">
            <dt class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Email</dt>
            <dd class="mt-1.5 break-all text-sm font-semibold text-highlighted">
              {{ user.email }}
            </dd>
          </div>
          <div class="rounded-xl border border-default bg-elevated/40 p-4">
            <dt class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Роль</dt>
            <dd class="mt-1.5 text-sm font-semibold text-highlighted">{{ user.role }}</dd>
          </div>
          <div class="rounded-xl border border-default bg-elevated/40 p-4">
            <dt class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Почта</dt>
            <dd class="mt-1.5">
              <UBadge
                :color="user.email_verified ? 'success' : 'warning'"
                variant="subtle"
                size="sm"
                :icon="user.email_verified ? 'i-lucide-badge-check' : 'i-lucide-mail-warning'"
              >
                {{ user.email_verified ? 'Подтверждена' : 'Не подтверждена' }}
              </UBadge>
            </dd>
          </div>
          <div class="rounded-xl border border-default bg-elevated/40 p-4 sm:col-span-2">
            <dt class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              ID пользователя
            </dt>
            <dd class="mt-1.5 break-all font-mono text-sm text-highlighted">{{ user.id }}</dd>
          </div>
        </dl>
      </section>

      <p class="mt-4 flex items-start gap-2 px-1 text-xs leading-5 text-muted">
        <UIcon name="i-lucide-info" class="mt-0.5 size-3.5 shrink-0" />
        Данные карточки доступны только администраторам. Если пользователь сменил имя, обновите
        карточку.
      </p>
    </template>
  </div>
</template>
