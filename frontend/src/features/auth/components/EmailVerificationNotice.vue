<script setup lang="ts">
import { useToast } from '@nuxt/ui/composables'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import { normalizeApiError } from '@/shared/api/errors'
import { formatCountdown } from '@/shared/utils/format'
import { resendVerificationEmail } from '../api/auth-api'
import { useSessionStore } from '../model/session'
import { getResendVerificationErrorMessage } from '../utils/auth-messages'

const NOTICE_STORAGE_KEY = 'aerotrip:verify-email-notice-shown'
const COOLDOWN_STORAGE_KEY = 'aerotrip:verify-email-resend-at'
const DEFAULT_COOLDOWN_SECONDS = 60

const session = useSessionStore()
const toast = useToast()

const modalOpen = ref(false)
const pending = ref(false)
const sent = ref(false)
const errorMessage = ref<string | null>(null)
const now = ref(Date.now())
const cooldownUntil = ref(0)

let timer: ReturnType<typeof setInterval> | undefined

const user = computed(() => session.user)
const unverified = computed(() => Boolean(user.value && !user.value.email_verified))
const email = computed(() => user.value?.email ?? '')
const remainingSeconds = computed(() =>
  Math.max(0, Math.ceil((cooldownUntil.value - now.value) / 1000)),
)
const cooldownActive = computed(() => remainingSeconds.value > 0)
const actionLabel = computed(() => {
  if (cooldownActive.value) return `Повторить через ${formatCountdown(remainingSeconds.value)}`
  return sent.value ? 'Отправить письмо ещё раз' : 'Подтвердить почту'
})

function saveCooldown(seconds: number): void {
  cooldownUntil.value = Date.now() + seconds * 1000
  now.value = Date.now()
  sessionStorage.setItem(COOLDOWN_STORAGE_KEY, String(cooldownUntil.value))
}

async function sendVerification(): Promise<void> {
  if (pending.value || cooldownActive.value || !unverified.value) return
  pending.value = true
  errorMessage.value = null

  try {
    await resendVerificationEmail()
    sent.value = true
    saveCooldown(DEFAULT_COOLDOWN_SECONDS)
    modalOpen.value = false
    toast.add({
      title: 'Письмо отправлено',
      description: `Проверьте ${email.value} и перейдите по ссылке из письма.`,
      color: 'success',
      icon: 'i-lucide-mail-check',
    })
  } catch (error) {
    const normalized = normalizeApiError(error)

    if (normalized.status === 409) {
      await session.refreshUser()
      modalOpen.value = false
      toast.add({
        title: 'Почта уже подтверждена',
        description: 'Статус аккаунта обновлён.',
        color: 'success',
        icon: 'i-lucide-badge-check',
      })
      return
    }

    if (normalized.status === 429) {
      saveCooldown(normalized.retryAfterSeconds ?? DEFAULT_COOLDOWN_SECONDS)
    }
    errorMessage.value = getResendVerificationErrorMessage(error)
  } finally {
    pending.value = false
  }
}

async function handleWindowFocus(): Promise<void> {
  if (!unverified.value) return
  const restored = await session.refreshUser()
  if (restored && !unverified.value) {
    modalOpen.value = false
  }
}

onMounted(() => {
  if (!unverified.value) return

  const savedCooldown = Number(sessionStorage.getItem(COOLDOWN_STORAGE_KEY))
  if (Number.isFinite(savedCooldown) && savedCooldown > Date.now()) {
    cooldownUntil.value = savedCooldown
  }

  timer = setInterval(() => {
    now.value = Date.now()
    if (cooldownUntil.value > 0 && cooldownUntil.value <= now.value) {
      cooldownUntil.value = 0
      sessionStorage.removeItem(COOLDOWN_STORAGE_KEY)
    }
  }, 250)

  if (sessionStorage.getItem(NOTICE_STORAGE_KEY) !== '1') {
    sessionStorage.setItem(NOTICE_STORAGE_KEY, '1')
    modalOpen.value = true
  }

  window.addEventListener('focus', handleWindowFocus)
})

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
  window.removeEventListener('focus', handleWindowFocus)
})
</script>

<template>
  <div v-if="unverified && user">
    <div
      class="flex flex-col gap-4 rounded-2xl border border-warning/35 bg-warning/10 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5"
      role="status"
      aria-live="polite"
    >
      <div class="flex min-w-0 items-start gap-3.5">
        <span
          class="grid size-10 shrink-0 place-items-center rounded-xl bg-warning/15 text-warning"
          aria-hidden="true"
        >
          <UIcon name="i-lucide-mail-warning" class="size-5" />
        </span>
        <div class="min-w-0">
          <div class="flex flex-wrap items-center gap-2">
            <p class="text-sm font-bold text-highlighted">Почта не подтверждена</p>
            <UBadge color="warning" variant="subtle" size="sm">Требуется действие</UBadge>
          </div>
          <p class="mt-1 break-words text-sm leading-6 text-muted">
            <template v-if="sent">
              Письмо со ссылкой отправлено на
              <span class="font-semibold text-toned">{{ email }}</span>. Перейдите по ссылке, чтобы
              активировать адрес.
            </template>
            <template v-else>
              Подтвердите адрес
              <span class="font-semibold text-toned">{{ email }}</span>, чтобы завершить настройку
              аккаунта и защитить его.
            </template>
          </p>
          <p
            v-if="errorMessage"
            class="mt-2 flex items-start gap-1.5 text-xs leading-5 text-error"
            role="alert"
          >
            <UIcon name="i-lucide-circle-alert" class="mt-0.5 size-3.5 shrink-0" />
            {{ errorMessage }}
          </p>
        </div>
      </div>

      <UButton
        class="shrink-0 justify-center py-2.5"
        :loading="pending"
        :disabled="cooldownActive"
        :icon="cooldownActive ? 'i-lucide-timer' : 'i-lucide-mail-check'"
        @click="sendVerification"
      >
        {{ actionLabel }}
      </UButton>
    </div>

    <UModal
      v-model:open="modalOpen"
      title="Подтвердите почту"
      description="Это займёт меньше минуты и защитит ваш аккаунт."
      :ui="{ content: 'sm:max-w-md' }"
    >
      <template #body>
        <div class="flex flex-col items-center px-2 py-3 text-center">
          <div
            class="grid size-16 place-items-center rounded-2xl bg-sun-400/20 text-sun-700 dark:text-sun-300"
            aria-hidden="true"
          >
            <UIcon name="i-lucide-mail-check" class="size-8" />
          </div>
          <h3 class="mt-4 text-lg font-extrabold tracking-[-0.025em] text-highlighted">
            Остался один шаг
          </h3>
          <p class="mt-2 max-w-sm text-sm leading-6 text-muted">
            Адрес
            <span class="font-semibold text-toned">{{ email }}</span>
            ещё не подтверждён. Отправьте письмо со ссылкой и перейдите по ней — после этого адрес
            будет активирован.
          </p>

          <div
            class="mt-5 flex w-full items-start gap-2.5 rounded-xl border border-default bg-elevated/50 px-3.5 py-3 text-left text-xs leading-5 text-muted"
          >
            <UIcon name="i-lucide-info" class="mt-0.5 size-4 shrink-0 text-primary" />
            <span>
              Письмо придёт на <span class="font-semibold text-toned">{{ email }}</span>. Проверьте
              также папку «Спам».
            </span>
          </div>

          <p
            v-if="errorMessage"
            class="mt-4 flex w-full items-start gap-2 rounded-xl bg-error/10 px-3.5 py-3 text-left text-xs leading-5 text-error"
            role="alert"
          >
            <UIcon name="i-lucide-circle-alert" class="mt-0.5 size-4 shrink-0" />
            {{ errorMessage }}
          </p>
          <p v-if="cooldownActive" class="mt-3 text-xs text-muted">
            Повторно отправить письмо можно через
            <span class="font-semibold tabular-nums text-toned">
              {{ formatCountdown(remainingSeconds) }}
            </span>
          </p>
        </div>
      </template>

      <template #footer>
        <div class="flex w-full flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <UButton
            color="neutral"
            variant="subtle"
            class="justify-center"
            @click="modalOpen = false"
          >
            Позже
          </UButton>
          <UButton
            class="justify-center py-2.5"
            :loading="pending"
            :disabled="cooldownActive"
            icon="i-lucide-mail-check"
            @click="sendVerification"
          >
            {{ actionLabel }}
          </UButton>
        </div>
      </template>
    </UModal>
  </div>
</template>
