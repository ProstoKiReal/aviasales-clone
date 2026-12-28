<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { useUsersQuery } from '@/entities/user/queries'
import type { User } from '@/entities/user/types'
import { useSessionStore } from '@/features/auth/model/session'
import { normalizeApiError } from '@/shared/api/errors'
import { getInitials } from '@/shared/utils/format'
import PageHeading from '@/shared/ui/PageHeading.vue'
import StatePanel from '@/shared/ui/StatePanel.vue'

const PAGE_SIZE = 8

const session = useSessionStore()
const usersQuery = useUsersQuery(computed(() => session.isAdmin))

const search = ref('')
const page = ref(1)

const filteredUsers = computed<User[]>(() => {
  const users = usersQuery.data.value ?? []
  const query = search.value.trim().toLowerCase()
  if (!query) return users
  return users.filter((user) =>
    [user.username, user.email, user.id, user.role].some((value) =>
      value.toLowerCase().includes(query),
    ),
  )
})

const pageCount = computed(() => Math.max(1, Math.ceil(filteredUsers.value.length / PAGE_SIZE)))
const pagedUsers = computed(() => {
  const start = (page.value - 1) * PAGE_SIZE
  return filteredUsers.value.slice(start, start + PAGE_SIZE)
})

watch(search, () => {
  page.value = 1
})

watch(pageCount, (count) => {
  if (page.value > count) page.value = count
})
</script>

<template>
  <div>
    <PageHeading
      eyebrow="Администрирование"
      title="Пользователи"
      description="Список зарегистрированных аккаунтов. Поиск работает по имени, email, роли и ID."
    >
      <template #actions>
        <UButton
          color="neutral"
          variant="subtle"
          icon="i-lucide-refresh-cw"
          :loading="usersQuery.isFetching.value"
          @click="usersQuery.refetch()"
        >
          Обновить
        </UButton>
      </template>
    </PageHeading>

    <section class="overflow-hidden rounded-2xl border border-default bg-default shadow-xs">
      <div
        class="flex flex-col gap-3 border-b border-default p-4 sm:flex-row sm:items-center sm:justify-between sm:px-5"
      >
        <div class="relative w-full sm:max-w-sm">
          <UInput
            v-model="search"
            icon="i-lucide-search"
            placeholder="Поиск по пользователям"
            size="md"
            class="w-full"
            aria-label="Поиск пользователей"
          />
        </div>
        <p
          v-if="!usersQuery.isPending.value && !usersQuery.isError.value"
          class="text-xs text-muted"
        >
          Найдено: <span class="font-semibold text-toned">{{ filteredUsers.length }}</span> из
          {{ usersQuery.data.value?.length ?? 0 }}
        </p>
      </div>

      <div v-if="usersQuery.isPending.value" class="divide-y divide-default" aria-busy="true">
        <div v-for="index in 6" :key="index" class="flex items-center gap-4 px-5 py-4">
          <USkeleton class="size-10 shrink-0 rounded-full" />
          <div class="flex-1 space-y-2">
            <USkeleton class="h-4 w-40 max-w-full" />
            <USkeleton class="h-3 w-56 max-w-full" />
          </div>
          <USkeleton class="hidden h-6 w-24 rounded-full sm:block" />
        </div>
      </div>

      <StatePanel
        v-else-if="usersQuery.isError.value"
        icon="i-lucide-cloud-off"
        tone="error"
        title="Не удалось загрузить пользователей"
        :description="normalizeApiError(usersQuery.error.value).message"
      >
        <UButton icon="i-lucide-refresh-cw" @click="usersQuery.refetch()">Повторить</UButton>
      </StatePanel>

      <StatePanel
        v-else-if="filteredUsers.length === 0"
        icon="i-lucide-user-search"
        :title="search.trim() ? 'Ничего не найдено' : 'Пользователей пока нет'"
        :description="
          search.trim()
            ? 'Попробуйте изменить запрос: имя, email, роль или часть ID.'
            : 'Когда появятся зарегистрированные аккаунты, они отобразятся здесь.'
        "
      >
        <UButton v-if="search.trim()" color="neutral" variant="subtle" @click="search = ''">
          Сбросить поиск
        </UButton>
      </StatePanel>

      <template v-else>
        <div class="overflow-x-auto">
          <table class="w-full min-w-[680px] border-collapse text-left">
            <thead>
              <tr
                class="border-b border-default bg-elevated/40 text-[0.68rem] font-bold uppercase tracking-[0.12em] text-muted"
              >
                <th class="px-5 py-3 font-bold">Пользователь</th>
                <th class="px-4 py-3 font-bold">Email</th>
                <th class="px-4 py-3 font-bold">Роль</th>
                <th class="px-5 py-3 text-right font-bold">Действие</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-default">
              <tr
                v-for="user in pagedUsers"
                :key="user.id"
                class="transition-colors hover:bg-elevated/40"
              >
                <td class="px-5 py-3.5">
                  <div class="flex items-center gap-3">
                    <UAvatar
                      :text="getInitials(user.username)"
                      size="md"
                      class="bg-primary/10 font-bold text-primary"
                    />
                    <div class="min-w-0">
                      <RouterLink
                        :to="{ name: 'admin-user-details', params: { id: user.id } }"
                        class="block max-w-52 truncate text-sm font-bold text-highlighted no-underline hover:text-primary"
                      >
                        {{ user.username }}
                      </RouterLink>
                      <p
                        class="mt-0.5 max-w-52 truncate font-mono text-[0.68rem] text-muted"
                        :title="user.id"
                      >
                        {{ user.id }}
                      </p>
                    </div>
                  </div>
                </td>
                <td class="px-4 py-3.5">
                  <span class="block max-w-60 truncate text-sm text-toned" :title="user.email">
                    {{ user.email }}
                  </span>
                </td>
                <td class="px-4 py-3.5">
                  <UBadge
                    :color="user.role === 'admin' ? 'primary' : 'neutral'"
                    variant="subtle"
                    size="sm"
                  >
                    {{ user.role === 'admin' ? 'Администратор' : 'Пользователь' }}
                  </UBadge>
                </td>
                <td class="px-5 py-3.5 text-right">
                  <UButton
                    :to="{ name: 'admin-user-details', params: { id: user.id } }"
                    color="neutral"
                    variant="ghost"
                    size="sm"
                    trailing-icon="i-lucide-arrow-right"
                  >
                    Открыть
                  </UButton>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div
          class="flex flex-col gap-3 border-t border-default px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:px-5"
        >
          <p class="text-xs text-muted">Страница {{ page }} из {{ pageCount }}</p>
          <div class="flex gap-2">
            <UButton
              color="neutral"
              variant="subtle"
              size="sm"
              icon="i-lucide-chevron-left"
              :disabled="page <= 1"
              @click="page -= 1"
            >
              Назад
            </UButton>
            <UButton
              color="neutral"
              variant="subtle"
              size="sm"
              trailing-icon="i-lucide-chevron-right"
              :disabled="page >= pageCount"
              @click="page += 1"
            >
              Вперёд
            </UButton>
          </div>
        </div>
      </template>
    </section>
  </div>
</template>
