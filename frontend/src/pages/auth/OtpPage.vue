<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import { useToast } from '@nuxt/ui/composables'
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { resendOtp } from '@/features/auth/api/auth-api'
import { getOtpErrorMessage } from '@/features/auth/utils/auth-messages'
import { otpSchema, type OtpFormValues } from '@/features/auth/model/schemas'
import { useSessionStore } from '@/features/auth/model/session'
import { normalizeApiError } from '@/shared/api/errors'
import { formatCountdown } from '@/shared/utils/format'
import { getSafeRedirect } from '@/shared/utils/navigation'

const RESEND_STORAGE_KEY = 'aerotrip:otp-resend-at'
const EMAIL_STORAGE_KEY = 'aerotrip:otp-email'
const RESEND_COOLDOWN_MS = 30_000

const route = useRoute()
const router = useRouter()
const session = useSessionStore()
const toast = useToast()

const state = reactive<OtpFormValues>({ otp_code: '' })
const pending = ref(false)
const resendPending = ref(false)
const formError = ref<string | null>(null)
const expired = ref(false)
const now = ref(Date.now())
const deadline = ref(Date.now() + RESEND_COOLDOWN_MS)
const email = ref<string | null>(null)

let timer: ReturnType<typeof setInterval> | undefined

const remainingSeconds = computed(() => Math.max(0, Math.ceil((deadline.value - now.value) / 1000)))
const resendAvailable = computed(() => remainingSeconds.value === 0)

onMounted(() => {
  now.value = Date.now()
  const savedDeadline = Number(sessionStorage.getItem(RESEND_STORAGE_KEY))
  deadline.value =
    Number.isFinite(savedDeadline) && savedDeadline > now.value
      ? savedDeadline
      : now.value + RESEND_COOLDOWN_MS
  sessionStorage.setItem(RESEND_STORAGE_KEY, String(deadline.value))
  email.value = sessionStorage.getItem(EMAIL_STORAGE_KEY)

  timer = setInterval(() => {
    now.value = Date.now()
  }, 250)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})

function onCodeInput(value: string | number): void {
  state.otp_code = String(value).replace(/\D/g, '').slice(0, 6)
  formError.value = null
  expired.value = false
}

async function finishLogin(): Promise<void> {
  sessionStorage.removeItem(RESEND_STORAGE_KEY)
  sessionStorage.removeItem(EMAIL_STORAGE_KEY)
  await router.replace(getSafeRedirect(route.query.redirect))
}

async function onSubmit(event: FormSubmitEvent<OtpFormValues>): Promise<void> {
  if (pending.value || expired.value) return
  pending.value = true
  formError.value = null

  try {
    await session.completeOtp(event.data.otp_code)
    toast.add({
      title: 'Вход выполнен',
      description: 'Добро пожаловать в личный кабинет.',
      color: 'success',
      icon: 'i-lucide-circle-check',
    })
    await finishLogin()
  } catch (error) {
    const normalized = normalizeApiError(error)
    if (normalized.status === 401) {
      expired.value = true
      formError.value = getOtpErrorMessage(error)
      sessionStorage.removeItem(RESEND_STORAGE_KEY)
    } else {
      formError.value = getOtpErrorMessage(error)
    }
  } finally {
    pending.value = false
  }
}

async function handleResend(): Promise<void> {
  if (resendPending.value || !resendAvailable.value) return
  resendPending.value = true
  formError.value = null

  try {
    await resendOtp()
    deadline.value = Date.now() + RESEND_COOLDOWN_MS
    sessionStorage.setItem(RESEND_STORAGE_KEY, String(deadline.value))
    now.value = Date.now()
    toast.add({
      title: 'Код отправлен повторно',
      description: 'Проверьте почту и Telegram.',
      color: 'success',
      icon: 'i-lucide-send',
    })
  } catch (error) {
    const normalized = normalizeApiError(error)
    if (normalized.status === 401) {
      expired.value = true
      formError.value = 'Время на ввод кода истекло. Войдите снова, чтобы получить новый код.'
    } else if (normalized.status === 429) {
      const wait = normalized.retryAfterSeconds ?? 60
      deadline.value = Date.now() + wait * 1000
      sessionStorage.setItem(RESEND_STORAGE_KEY, String(deadline.value))
      now.value = Date.now()
      formError.value = 'Слишком часто. Попробуйте запросить код чуть позже.'
    } else {
      formError.value = normalized.message
    }
  } finally {
    resendPending.value = false
  }
}

function goToLogin(): void {
  void router.push({
    name: 'login',
    query: route.query.redirect ? { redirect: route.query.redirect } : {},
  })
}
</script>

<template>
  <section class="rounded-3xl border border-default bg-default p-6 shadow-card sm:p-8">
    <div class="mb-6">
      <div class="mb-4 grid size-11 place-items-center rounded-2xl bg-primary/10 text-primary">
        <UIcon name="i-lucide-message-square-code" class="size-5.5" />
      </div>
      <p class="text-xs font-bold uppercase tracking-[0.16em] text-primary">Защита входа</p>
      <h1 class="mt-2 text-2xl font-extrabold tracking-[-0.035em] text-highlighted sm:text-3xl">
        Введите код
      </h1>
      <p class="mt-2 text-sm leading-6 text-muted">
        Мы отправили шестизначный код
        <template v-if="email">
          на <span class="font-semibold text-toned">{{ email }}</span>
        </template>
        <template v-else>на вашу почту или в Telegram</template>. Код действует несколько минут.
      </p>
    </div>

    <UAlert
      v-if="expired"
      class="mb-5"
      color="warning"
      variant="subtle"
      icon="i-lucide-timer-off"
      title="Сессия входа истекла"
      description="Код больше не принимается. Начните вход заново — мы отправим новый."
    />

    <UForm
      :schema="otpSchema"
      :state="state"
      class="space-y-4"
      :disabled="pending || expired"
      @submit="onSubmit"
    >
      <UFormField label="Код из письма" name="otp_code" required>
        <UInput
          :model-value="state.otp_code"
          type="text"
          inputmode="numeric"
          autocomplete="one-time-code"
          placeholder="000000"
          size="xl"
          maxlength="6"
          class="w-full [&_input]:text-center [&_input]:text-2xl [&_input]:font-bold [&_input]:tracking-[0.45em] [&_input]:tabular-nums"
          @update:model-value="onCodeInput"
        />
      </UFormField>

      <UAlert
        v-if="formError"
        color="error"
        variant="subtle"
        icon="i-lucide-circle-alert"
        :title="formError"
        role="alert"
      />

      <UButton
        v-if="!expired"
        type="submit"
        block
        size="lg"
        class="py-3"
        :loading="pending"
        trailing-icon="i-lucide-log-in"
      >
        Войти
      </UButton>
      <UButton
        v-else
        block
        size="lg"
        class="py-3"
        trailing-icon="i-lucide-arrow-right"
        @click="goToLogin"
      >
        Начать вход заново
      </UButton>
    </UForm>

    <div class="mt-5 flex flex-wrap items-center justify-between gap-2 text-sm">
      <UButton
        color="neutral"
        variant="link"
        :disabled="!resendAvailable || resendPending || expired"
        :loading="resendPending"
        @click="handleResend"
      >
        {{
          resendAvailable
            ? 'Отправить код ещё раз'
            : `Повторить через ${formatCountdown(remainingSeconds)}`
        }}
      </UButton>
      <UButton color="neutral" variant="link" icon="i-lucide-arrow-left" @click="goToLogin">
        Другой email
      </UButton>
    </div>

    <p class="mt-3 text-xs leading-5 text-muted">
      Никому не сообщайте код. Сотрудники сервиса никогда не спрашивают его.
    </p>
  </section>
</template>
