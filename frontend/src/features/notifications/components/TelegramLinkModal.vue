<script setup lang="ts">
import { useToast } from '@nuxt/ui/composables'
import { computed, onBeforeUnmount, ref, watch } from 'vue'

import { useTelegramLinkMutation } from '@/entities/notification/queries'
import type { TelegramLink } from '@/entities/notification/types'
import { normalizeApiError } from '@/shared/api/errors'
import { formatCountdown } from '@/shared/utils/format'

const props = defineProps<{
  linked: boolean
  refresh: () => Promise<unknown>
}>()

const open = defineModel<boolean>('open', { required: true })
const toast = useToast()
const createLink = useTelegramLinkMutation()

const link = ref<TelegramLink | null>(null)
const loading = ref(false)
const errorMessage = ref<string | null>(null)
const now = ref(Date.now())
const copied = ref(false)

let countdownTimer: ReturnType<typeof setInterval> | undefined
let pollTimer: ReturnType<typeof setInterval> | undefined
let copyTimer: ReturnType<typeof setTimeout> | undefined
let requestGeneration = 0

const expiresAt = computed(() => (link.value ? Date.parse(link.value.expires_at) : 0))
const remainingSeconds = computed(() =>
  Math.max(0, Math.ceil((expiresAt.value - now.value) / 1000)),
)
const expired = computed(() => Boolean(link.value) && remainingSeconds.value === 0)

function stopTimers(): void {
  if (countdownTimer) clearInterval(countdownTimer)
  if (pollTimer) clearInterval(pollTimer)
  countdownTimer = undefined
  pollTimer = undefined
}

function startTimers(): void {
  stopTimers()
  now.value = Date.now()
  countdownTimer = setInterval(() => {
    now.value = Date.now()
  }, 500)
  pollTimer = setInterval(async () => {
    if (!open.value || !link.value || props.linked || Date.now() >= expiresAt.value) return
    try {
      await props.refresh()
    } catch {
      // Следующая попытка произойдёт через несколько секунд.
    }
  }, 3000)
}

async function createNewLink(): Promise<void> {
  if (loading.value) return
  const generation = ++requestGeneration
  loading.value = true
  errorMessage.value = null
  copied.value = false
  stopTimers()

  try {
    const created = await createLink.mutateAsync()
    if (generation !== requestGeneration || !open.value) return
    link.value = created
    startTimers()
  } catch (error) {
    if (generation !== requestGeneration || !open.value) return
    const normalized = normalizeApiError(error)
    link.value = null
    errorMessage.value =
      normalized.code === 'telegram_not_configured' || normalized.status === 503
        ? 'Привязка Telegram пока не настроена на сервере. Попробуйте позже.'
        : normalized.message
  } finally {
    if (generation === requestGeneration) {
      loading.value = false
    }
  }
}

function resetState(): void {
  requestGeneration += 1
  stopTimers()
  loading.value = false
  link.value = null
  errorMessage.value = null
  copied.value = false
  if (copyTimer) clearTimeout(copyTimer)
  copyTimer = undefined
}

async function copyLink(): Promise<void> {
  if (!link.value) return
  try {
    await navigator.clipboard.writeText(link.value.link)
    copied.value = true
    toast.add({ title: 'Ссылка скопирована', color: 'success', icon: 'i-lucide-check' })
    if (copyTimer) clearTimeout(copyTimer)
    copyTimer = setTimeout(() => {
      copied.value = false
    }, 2500)
  } catch {
    toast.add({
      title: 'Не удалось скопировать ссылку',
      description: 'Выделите ссылку и скопируйте её вручную.',
      color: 'error',
      icon: 'i-lucide-circle-alert',
    })
  }
}

watch(
  open,
  (isOpen) => {
    if (isOpen) {
      void createNewLink()
    } else {
      resetState()
    }
  },
  { immediate: true },
)

watch(
  () => props.linked,
  (linked) => {
    if (linked) {
      stopTimers()
      copied.value = false
    }
  },
)

onBeforeUnmount(() => {
  stopTimers()
  if (copyTimer) clearTimeout(copyTimer)
})
</script>

<template>
  <UModal
    v-model:open="open"
    title="Привязка Telegram"
    description="Откройте ссылку и отправьте боту команду — мы автоматически проверим привязку."
    :ui="{ content: 'sm:max-w-lg' }"
  >
    <template #body>
      <div v-if="linked" class="flex flex-col items-center py-6 text-center">
        <div class="mb-4 grid size-14 place-items-center rounded-2xl bg-success/10 text-success">
          <UIcon name="i-lucide-badge-check" class="size-7" />
        </div>
        <h3 class="text-lg font-bold text-highlighted">Telegram привязан</h3>
        <p class="mt-2 max-w-sm text-sm leading-6 text-muted">
          Теперь можно принимать уведомления в Telegram. Канал уже включён в настройках.
        </p>
      </div>

      <div v-else-if="loading" class="flex flex-col items-center py-8 text-center">
        <UIcon name="i-lucide-loader-circle" class="size-7 animate-spin text-primary" />
        <p class="mt-3 text-sm text-muted">Создаём персональную ссылку…</p>
      </div>

      <div v-else-if="errorMessage" class="space-y-4">
        <UAlert
          color="error"
          variant="subtle"
          icon="i-lucide-circle-alert"
          title="Ссылка не создана"
          :description="errorMessage"
        />
        <UButton block size="lg" icon="i-lucide-refresh-cw" @click="createNewLink">
          Попробовать снова
        </UButton>
      </div>

      <div v-else-if="link" class="space-y-4">
        <div v-if="expired" class="rounded-2xl border border-warning/30 bg-warning/10 p-4">
          <p class="flex items-center gap-2 text-sm font-semibold text-warning">
            <UIcon name="i-lucide-timer-off" class="size-4.5" />
            Срок действия ссылки истёк
          </p>
          <p class="mt-1.5 text-sm leading-6 text-muted">
            Создайте новую ссылку — старая уже не сработает.
          </p>
        </div>

        <template v-else>
          <div class="rounded-2xl border border-default bg-elevated/60 p-4">
            <div class="flex items-center justify-between gap-3">
              <div class="flex min-w-0 items-center gap-3">
                <span
                  class="grid size-10 shrink-0 place-items-center rounded-xl bg-[#229ED9]/15 text-[#229ED9]"
                >
                  <UIcon name="i-lucide-send" class="size-5" />
                </span>
                <div class="min-w-0">
                  <p class="text-sm font-bold text-highlighted">@{{ link.bot_username }}</p>
                  <p class="truncate text-xs text-muted">Одноразовая ссылка для привязки</p>
                </div>
              </div>
              <UBadge color="warning" variant="subtle" class="shrink-0 tabular-nums">
                {{ formatCountdown(remainingSeconds) }}
              </UBadge>
            </div>

            <div
              class="mt-4 flex items-center gap-2 rounded-xl border border-default bg-default px-3 py-2"
            >
              <code class="min-w-0 flex-1 truncate text-xs text-toned">{{ link.link }}</code>
              <UButton
                color="neutral"
                variant="ghost"
                size="xs"
                :icon="copied ? 'i-lucide-check' : 'i-lucide-copy'"
                :aria-label="copied ? 'Ссылка скопирована' : 'Скопировать ссылку'"
                @click="copyLink"
              />
            </div>
          </div>

          <ol class="space-y-2.5 text-sm leading-6 text-muted">
            <li class="flex gap-3">
              <span
                class="grid size-6 shrink-0 place-items-center rounded-full bg-primary/10 text-xs font-bold text-primary"
                >1</span
              >
              Нажмите «Открыть Telegram» и запустите бота по ссылке.
            </li>
            <li class="flex gap-3">
              <span
                class="grid size-6 shrink-0 place-items-center rounded-full bg-primary/10 text-xs font-bold text-primary"
                >2</span
              >
              Отправьте появившееся сообщение — обычно достаточно кнопки «Start».
            </li>
            <li class="flex gap-3">
              <span
                class="grid size-6 shrink-0 place-items-center rounded-full bg-primary/10 text-xs font-bold text-primary"
                >3</span
              >
              Вернитесь сюда: статус обновится автоматически.
            </li>
          </ol>

          <div
            class="flex items-center gap-2 rounded-xl bg-primary/5 px-3.5 py-3 text-xs leading-5 text-muted"
          >
            <UIcon
              name="i-lucide-refresh-cw"
              class="size-4 shrink-0 animate-spin text-primary [animation-duration:2.4s]"
            />
            Ожидаем подтверждение в Telegram…
          </div>

          <UButton
            :to="link.link"
            target="_blank"
            rel="noopener noreferrer"
            block
            size="lg"
            class="py-3"
            icon="i-lucide-external-link"
          >
            Открыть Telegram
          </UButton>
        </template>
      </div>
    </template>

    <template #footer>
      <div class="flex w-full flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <UButton color="neutral" variant="subtle" @click="open = false">
          {{ linked ? 'Готово' : 'Закрыть' }}
        </UButton>
        <UButton
          v-if="expired || errorMessage"
          icon="i-lucide-refresh-cw"
          :loading="loading"
          @click="createNewLink"
        >
          Создать новую ссылку
        </UButton>
      </div>
    </template>
  </UModal>
</template>
