<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import PasswordInput from '@/shared/ui/PasswordInput.vue'
import { login } from '../api/auth-api'
import { getLoginErrorMessage } from '../utils/auth-messages'
import { loginSchema, type LoginFormValues } from '../model/schemas'

const route = useRoute()
const router = useRouter()

const state = reactive<LoginFormValues>({
  email: '',
  password: '',
})

const pending = ref(false)
const formError = ref<string | null>(null)

const reasonTitle =
  route.query.reason === 'session-expired'
    ? 'Сессия истекла'
    : route.query.reason === 'password-changed'
      ? 'Пароль изменён'
      : null

const reasonDescription =
  route.query.reason === 'session-expired'
    ? 'Войдите снова, чтобы продолжить с того же места.'
    : route.query.reason === 'password-changed'
      ? 'Мы завершили текущую сессию. Войдите с новым паролем.'
      : null

async function onSubmit(event: FormSubmitEvent<LoginFormValues>): Promise<void> {
  if (pending.value) return
  pending.value = true
  formError.value = null

  try {
    await login(event.data)
    sessionStorage.setItem('aerotrip:otp-email', event.data.email)
    sessionStorage.setItem('aerotrip:otp-resend-at', String(Date.now() + 30_000))
    const redirect = route.query.redirect
    await router.push({
      name: 'otp',
      query: typeof redirect === 'string' ? { redirect } : {},
    })
  } catch (error) {
    formError.value = getLoginErrorMessage(error)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <section class="rounded-3xl border border-default bg-default p-6 shadow-card sm:p-8">
    <div class="mb-6">
      <p class="text-xs font-bold uppercase tracking-[0.16em] text-primary">Вход в кабинет</p>
      <h1 class="mt-2 text-2xl font-extrabold tracking-[-0.035em] text-highlighted sm:text-3xl">
        С возвращением
      </h1>
      <p class="mt-2 text-sm leading-6 text-muted">
        Введите email и пароль — затем отправим код подтверждения.
      </p>
    </div>

    <UAlert
      v-if="reasonTitle"
      class="mb-5"
      :color="route.query.reason === 'session-expired' ? 'warning' : 'success'"
      variant="subtle"
      :icon="route.query.reason === 'session-expired' ? 'i-lucide-clock' : 'i-lucide-shield-check'"
      :title="reasonTitle"
      :description="reasonDescription ?? undefined"
    />

    <UForm
      :schema="loginSchema"
      :state="state"
      class="space-y-4"
      :disabled="pending"
      @submit="onSubmit"
    >
      <UFormField label="Email" name="email" required>
        <UInput
          v-model="state.email"
          type="email"
          autocomplete="email"
          placeholder="you@example.com"
          size="lg"
          icon="i-lucide-mail"
          class="w-full"
        />
      </UFormField>

      <UFormField label="Пароль" name="password" required>
        <PasswordInput
          v-model="state.password"
          autocomplete="current-password"
          placeholder="Ваш пароль"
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
        type="submit"
        block
        size="lg"
        class="py-3"
        :loading="pending"
        trailing-icon="i-lucide-arrow-right"
      >
        Получить код
      </UButton>
    </UForm>

    <p class="mt-6 text-center text-sm text-muted">
      Ещё нет аккаунта?
      <RouterLink
        :to="{
          name: 'register',
          query: route.query.redirect ? { redirect: route.query.redirect } : {},
        }"
        class="font-semibold text-primary no-underline hover:underline"
      >
        Зарегистрироваться
      </RouterLink>
    </p>
  </section>
</template>
