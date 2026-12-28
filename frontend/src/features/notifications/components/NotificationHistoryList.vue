<script setup lang="ts">
import { computed } from 'vue'

import { useNotificationHistoryQuery } from '@/entities/notification/queries'
import type { NotificationItem } from '@/entities/notification/types'
import { normalizeApiError } from '@/shared/api/errors'
import { formatDateTime } from '@/shared/utils/format'
import StatePanel from '@/shared/ui/StatePanel.vue'

const TYPE_LABELS: Record<string, string> = {
  email_verification: 'Подтверждение почты',
  otp: 'Код входа',
}

const STATUS_META: Record<
  string,
  { label: string; color: 'success' | 'error' | 'neutral' | 'warning' }
> = {
  sent: { label: 'Отправлено', color: 'success' },
  failed: { label: 'Ошибка', color: 'error' },
  skipped: { label: 'Пропущено', color: 'neutral' },
}

const CHANNEL_META: Record<string, { label: string; icon: string; class: string }> = {
  email: { label: 'Email', icon: 'i-lucide-mail', class: 'bg-primary/10 text-primary' },
  telegram: { label: 'Telegram', icon: 'i-lucide-send', class: 'bg-[#229ED9]/15 text-[#229ED9]' },
}

const historyQuery = useNotificationHistoryQuery()

const notifications = computed<NotificationItem[]>(() =>
  (historyQuery.data.value?.pages ?? []).flatMap((page) => page.notifications),
)

function typeLabel(type: string): string {
  return TYPE_LABELS[type] ?? type
}

function statusMeta(status: string): {
  label: string
  color: 'success' | 'error' | 'neutral' | 'warning'
} {
  return STATUS_META[status] ?? { label: status, color: 'neutral' }
}

function channelMeta(channel: string): { label: string; icon: string; class: string } {
  return (
    CHANNEL_META[channel] ?? {
      label: channel,
      icon: 'i-lucide-bell',
      class: 'bg-elevated text-toned',
    }
  )
}
</script>

<template>
  <div>
    <div
      v-if="historyQuery.isPending.value"
      class="overflow-hidden rounded-2xl border border-default bg-default shadow-xs"
      aria-busy="true"
      aria-label="Загрузка истории уведомлений"
    >
      <div
        v-for="index in 5"
        :key="index"
        class="flex items-center gap-4 border-b border-default px-5 py-4 last:border-b-0"
      >
        <USkeleton class="size-10 shrink-0 rounded-xl" />
        <div class="min-w-0 flex-1 space-y-2">
          <USkeleton class="h-4 w-44 max-w-full" />
          <USkeleton class="h-3 w-64 max-w-full" />
        </div>
        <USkeleton class="hidden h-6 w-24 rounded-full sm:block" />
      </div>
    </div>

    <div
      v-else-if="historyQuery.isError.value && notifications.length === 0"
      class="rounded-2xl border border-default bg-default shadow-xs"
    >
      <StatePanel
        icon="i-lucide-cloud-off"
        tone="error"
        title="История недоступна"
        :description="normalizeApiError(historyQuery.error.value).message"
      >
        <UButton icon="i-lucide-refresh-cw" @click="historyQuery.refetch()">Повторить</UButton>
      </StatePanel>
    </div>

    <div
      v-else-if="notifications.length === 0"
      class="rounded-2xl border border-default bg-default shadow-xs"
    >
      <StatePanel
        icon="i-lucide-bell-off"
        title="Пока нет отправленных уведомлений"
        description="Здесь появятся письма и сообщения в Telegram, которые сервис отправил на ваш аккаунт."
      />
    </div>

    <template v-else>
      <div class="overflow-hidden rounded-2xl border border-default bg-default shadow-xs">
        <div
          class="hidden grid-cols-[minmax(0,1.35fr)_minmax(0,0.8fr)_minmax(0,1fr)_auto] gap-4 border-b border-default bg-elevated/40 px-5 py-3 text-[0.68rem] font-bold uppercase tracking-[0.12em] text-muted md:grid"
        >
          <span>Уведомление</span>
          <span>Канал</span>
          <span>Получатель</span>
          <span>Статус</span>
        </div>

        <ul class="divide-y divide-default">
          <li
            v-for="item in notifications"
            :key="item.id"
            class="grid gap-3 px-5 py-4 md:grid-cols-[minmax(0,1.35fr)_minmax(0,0.8fr)_minmax(0,1fr)_auto] md:items-center md:gap-4"
          >
            <div class="flex min-w-0 items-center gap-3">
              <span
                class="grid size-10 shrink-0 place-items-center rounded-xl"
                :class="channelMeta(item.channel).class"
              >
                <UIcon :name="channelMeta(item.channel).icon" class="size-4.5" />
              </span>
              <div class="min-w-0">
                <p class="truncate text-sm font-bold text-highlighted">
                  {{ typeLabel(item.type) }}
                </p>
                <p class="mt-0.5 text-xs text-muted">{{ formatDateTime(item.created_at) }}</p>
              </div>
            </div>

            <div class="flex items-center gap-2 text-sm text-toned">
              <UIcon :name="channelMeta(item.channel).icon" class="size-4 text-muted md:hidden" />
              {{ channelMeta(item.channel).label }}
            </div>

            <div class="min-w-0 text-sm text-toned">
              <span class="text-xs text-muted md:hidden">Получатель: </span>
              <span class="block truncate" :title="item.recipient">{{
                item.recipient || '—'
              }}</span>
            </div>

            <div class="flex items-center justify-between gap-3 md:justify-end">
              <UBadge :color="statusMeta(item.status).color" variant="subtle" size="sm">
                {{ statusMeta(item.status).label }}
              </UBadge>
            </div>
          </li>
        </ul>
      </div>

      <div class="mt-5 flex flex-col items-center gap-2">
        <UButton
          v-if="historyQuery.hasNextPage.value"
          variant="subtle"
          color="neutral"
          :loading="historyQuery.isFetchingNextPage.value"
          :disabled="historyQuery.isFetchingNextPage.value"
          trailing-icon="i-lucide-arrow-down"
          @click="historyQuery.fetchNextPage()"
        >
          Показать ещё
        </UButton>
        <UAlert
          v-if="historyQuery.isFetchNextPageError.value"
          color="error"
          variant="subtle"
          icon="i-lucide-circle-alert"
          title="Не удалось загрузить следующую часть истории"
        />
        <p v-if="!historyQuery.hasNextPage.value" class="text-xs text-muted">
          Вы просмотрели все уведомления
        </p>
      </div>
    </template>
  </div>
</template>
