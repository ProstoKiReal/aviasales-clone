<script setup lang="ts">
import { useToast } from '@nuxt/ui/composables'
import { ref } from 'vue'

import {
  useNotificationSettingsQuery,
  useUpdateNotificationSettingsMutation,
} from '@/entities/notification/queries'
import type { UpdateNotificationSettingsPayload } from '@/entities/notification/types'
import { normalizeApiError } from '@/shared/api/errors'
import StatePanel from '@/shared/ui/StatePanel.vue'
import TelegramLinkModal from './TelegramLinkModal.vue'

const CATEGORY_LABELS: Record<string, string> = {
  auth: 'Вход и безопасность',
}

const CATEGORY_DESCRIPTIONS: Record<string, string> = {
  auth: 'Коды входа, подтверждение почты и другие обязательные события аккаунта.',
}

const toast = useToast()
const settingsQuery = useNotificationSettingsQuery()
const updateMutation = useUpdateNotificationSettingsMutation()

const pending = ref(false)
const telegramOpen = ref(false)

function categoryLabel(key: string): string {
  return CATEGORY_LABELS[key] ?? key
}

function categoryDescription(key: string): string {
  return CATEGORY_DESCRIPTIONS[key] ?? 'Категория уведомлений'
}

function isLocked(key: string): boolean {
  return key === 'auth'
}

function refreshSettings(): Promise<unknown> {
  return settingsQuery.refetch()
}

async function patchSettings(
  payload: UpdateNotificationSettingsPayload,
  successMessage?: string,
): Promise<void> {
  if (pending.value) return
  pending.value = true

  try {
    await updateMutation.mutateAsync(payload)
    if (successMessage) {
      toast.add({ title: successMessage, color: 'success', icon: 'i-lucide-check' })
    }
  } catch (error) {
    const normalized = normalizeApiError(error)
    const message =
      normalized.code === 'telegram_not_linked'
        ? 'Сначала привяжите Telegram, затем включите канал.'
        : normalized.code === 'auth_notifications_locked'
          ? 'Уведомления о безопасности отключить нельзя.'
          : normalized.message
    toast.add({
      title: 'Не удалось сохранить настройки',
      description: message,
      color: 'error',
      icon: 'i-lucide-circle-alert',
    })
    await settingsQuery.refetch()
  } finally {
    pending.value = false
  }
}

function toggleCategory(key: string, value: boolean): void {
  const current = settingsQuery.data.value?.categories ?? {}
  void patchSettings({ categories: { ...current, [key]: value } })
}
</script>

<template>
  <div
    v-if="settingsQuery.isPending.value"
    class="space-y-5"
    aria-busy="true"
    aria-label="Загрузка настроек"
  >
    <div class="rounded-2xl border border-default bg-default p-6 shadow-xs">
      <USkeleton class="h-6 w-48" />
      <div class="mt-6 space-y-5">
        <div v-for="index in 2" :key="index" class="flex items-center justify-between gap-4">
          <div class="flex items-center gap-3">
            <USkeleton class="size-10 rounded-xl" />
            <div class="space-y-2">
              <USkeleton class="h-4 w-36" />
              <USkeleton class="h-3 w-52 max-w-full" />
            </div>
          </div>
          <USkeleton class="h-6 w-11 rounded-full" />
        </div>
      </div>
    </div>
  </div>

  <div
    v-else-if="settingsQuery.isError.value"
    class="rounded-2xl border border-default bg-default shadow-xs"
  >
    <StatePanel
      icon="i-lucide-cloud-off"
      tone="error"
      title="Не удалось загрузить настройки"
      :description="normalizeApiError(settingsQuery.error.value).message"
    >
      <UButton icon="i-lucide-refresh-cw" @click="settingsQuery.refetch()">Повторить</UButton>
    </StatePanel>
  </div>

  <div v-else-if="settingsQuery.data.value" class="space-y-5">
    <section class="rounded-2xl border border-default bg-default shadow-xs">
      <div class="border-b border-default px-5 py-5 sm:px-6">
        <h2 class="text-base font-bold tracking-[-0.02em] text-highlighted">Каналы доставки</h2>
        <p class="mt-1 text-sm leading-6 text-muted">
          Выберите, куда отправлять уведомления. Для входа в аккаунт всегда используется защищённый
          канал.
        </p>
      </div>

      <div class="divide-y divide-default">
        <div class="flex items-start justify-between gap-4 px-5 py-5 sm:px-6">
          <div class="flex min-w-0 items-start gap-3.5">
            <span
              class="grid size-10 shrink-0 place-items-center rounded-xl bg-primary/10 text-primary"
            >
              <UIcon name="i-lucide-mail" class="size-5" />
            </span>
            <div class="min-w-0">
              <p class="text-sm font-bold text-highlighted">Email</p>
              <p class="mt-1 text-sm leading-6 text-muted">
                Письма на адрес из профиля. Коды входа придут сюда, если Telegram недоступен.
              </p>
            </div>
          </div>
          <USwitch
            :model-value="settingsQuery.data.value.email_enabled"
            :disabled="pending"
            :loading="pending"
            color="primary"
            aria-label="Уведомления по email"
            @update:model-value="(value) => patchSettings({ email_enabled: Boolean(value) })"
          />
        </div>

        <div
          class="flex flex-col gap-4 px-5 py-5 sm:flex-row sm:items-start sm:justify-between sm:px-6"
        >
          <div class="flex min-w-0 items-start gap-3.5">
            <span
              class="grid size-10 shrink-0 place-items-center rounded-xl bg-[#229ED9]/15 text-[#229ED9]"
            >
              <UIcon name="i-lucide-send" class="size-5" />
            </span>
            <div class="min-w-0">
              <div class="flex flex-wrap items-center gap-2">
                <p class="text-sm font-bold text-highlighted">Telegram</p>
                <UBadge
                  :color="settingsQuery.data.value.telegram_linked ? 'success' : 'neutral'"
                  variant="subtle"
                  size="sm"
                >
                  {{ settingsQuery.data.value.telegram_linked ? 'Привязан' : 'Не привязан' }}
                </UBadge>
              </div>
              <p class="mt-1 text-sm leading-6 text-muted">
                {{
                  settingsQuery.data.value.telegram_linked
                    ? 'Быстрые уведомления и коды входа в мессенджере.'
                    : 'Привяжите Telegram, чтобы включить этот канал.'
                }}
              </p>
              <UButton
                v-if="!settingsQuery.data.value.telegram_linked"
                class="mt-3"
                size="sm"
                variant="subtle"
                icon="i-lucide-link"
                @click="telegramOpen = true"
              >
                Привязать Telegram
              </UButton>
            </div>
          </div>
          <USwitch
            :model-value="settingsQuery.data.value.telegram_enabled"
            :disabled="!settingsQuery.data.value.telegram_linked || pending"
            :loading="pending"
            color="primary"
            aria-label="Уведомления в Telegram"
            @update:model-value="(value) => patchSettings({ telegram_enabled: Boolean(value) })"
          />
        </div>
      </div>
    </section>

    <section class="rounded-2xl border border-default bg-default shadow-xs">
      <div class="border-b border-default px-5 py-5 sm:px-6">
        <h2 class="text-base font-bold tracking-[-0.02em] text-highlighted">Категории</h2>
        <p class="mt-1 text-sm leading-6 text-muted">
          Управляйте темами уведомлений. Сервисные сообщения о безопасности остаются включёнными.
        </p>
      </div>

      <div class="divide-y divide-default">
        <div
          v-for="(enabled, key) in settingsQuery.data.value.categories"
          :key="key"
          class="flex items-start justify-between gap-4 px-5 py-5 sm:px-6"
        >
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-2">
              <p class="text-sm font-bold text-highlighted">{{ categoryLabel(String(key)) }}</p>
              <UBadge v-if="isLocked(String(key))" color="neutral" variant="subtle" size="sm">
                <UIcon name="i-lucide-lock" class="size-3" />
                Всегда включено
              </UBadge>
            </div>
            <p class="mt-1 text-sm leading-6 text-muted">{{ categoryDescription(String(key)) }}</p>
          </div>
          <USwitch
            :model-value="isLocked(String(key)) ? true : enabled"
            :disabled="isLocked(String(key)) || pending"
            :loading="pending"
            color="primary"
            :aria-label="`Категория ${categoryLabel(String(key))}`"
            @update:model-value="(value) => toggleCategory(String(key), Boolean(value))"
          />
        </div>
      </div>
    </section>

    <div
      class="flex items-start gap-3 rounded-2xl border border-default bg-elevated/50 px-4 py-3.5 text-sm leading-6 text-muted"
    >
      <UIcon name="i-lucide-shield-check" class="mt-0.5 size-4.5 shrink-0 text-primary" />
      <p>
        Коды входа и подтверждение почты относятся к безопасности аккаунта. Если Telegram не
        привязан, они придут на email, даже когда рассылка отключена.
      </p>
    </div>

    <TelegramLinkModal
      v-model:open="telegramOpen"
      :linked="settingsQuery.data.value.telegram_linked"
      :refresh="refreshSettings"
    />
  </div>
</template>
