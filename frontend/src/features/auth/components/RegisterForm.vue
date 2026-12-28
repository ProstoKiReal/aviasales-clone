<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import { reactive, ref } from 'vue'

import PasswordChecklist from '@/shared/ui/PasswordChecklist.vue'
import PasswordInput from '@/shared/ui/PasswordInput.vue'
import StatePanel from '@/shared/ui/StatePanel.vue'
import { register } from '../api/auth-api'
import { getRegisterErrorMessage } from '../utils/auth-messages'
import { registerSchema, type RegisterFormValues } from '../model/schemas'

const state = reactive<RegisterFormValues>({
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
})

const pending = ref(false)
const formError = ref<string | null>(null)
const registeredEmail = ref<string | null>(null)

async function onSubmit(event: FormSubmitEvent<RegisterFormValues>): Promise<void> {
  if (pending.value) return
  pending.value = true
  formError.value = null

  try {
    const user = await register({
      username: event.data.username,
      email: event.data.email,
      password: event.data.password,
    })
    registeredEmail.value = user.email
    state.username = ''
    state.email = ''
    state.password = ''
    state.confirmPassword = ''
  } catch (error) {
    formError.value = getRegisterErrorMessage(error)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <section class="rounded-3xl border border-default bg-default p-6 shadow-card sm:p-8">
    <template v-if="registeredEmail">
      <StatePanel
        icon="i-lucide-mail-check"
        tone="success"
        title="Проверьте почту"
        :description="`Мы отправили письмо со ссылкой для подтверждения на ${registeredEmail}. Перейдите по ней, чтобы завершить регистрацию.`"
      >
        <UButton :to="{ name: 'login' }" size="lg">Перейти ко входу</UButton>
      </StatePanel>
      <p class="mt-2 text-center text-xs leading-5 text-muted">
        Письмо не пришло? Проверьте папку «Спам» и правильность адреса.
      </p>
    </template>

    <template v-else>
      <div class="mb-6">
        <p class="text-xs font-bold uppercase tracking-[0.16em] text-primary">Новый аккаунт</p>
        <h1 class="mt-2 text-2xl font-extrabold tracking-[-0.035em] text-highlighted sm:text-3xl">
          Создайте профиль
        </h1>
        <p class="mt-2 text-sm leading-6 text-muted">
          Один аккаунт для билетов, истории поездок и уведомлений.
        </p>
      </div>

      <UForm
        :schema="registerSchema"
        :state="state"
        class="space-y-4"
        :disabled="pending"
        @submit="onSubmit"
      >
        <UFormField label="Имя пользователя" name="username" required>
          <UInput
            v-model="state.username"
            autocomplete="username"
            placeholder="Например, Анна"
            size="lg"
            icon="i-lucide-user-round"
            class="w-full"
          />
        </UFormField>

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
            autocomplete="new-password"
            placeholder="Придумайте пароль"
          />
        </UFormField>

        <PasswordChecklist :password="state.password" />

        <UFormField label="Повторите пароль" name="confirmPassword" required>
          <PasswordInput
            v-model="state.confirmPassword"
            autocomplete="new-password"
            placeholder="Ещё раз"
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
          Зарегистрироваться
        </UButton>
      </UForm>

      <p class="mt-6 text-center text-sm text-muted">
        Уже есть аккаунт?
        <RouterLink
          :to="{ name: 'login' }"
          class="font-semibold text-primary no-underline hover:underline"
        >
          Войти
        </RouterLink>
      </p>
    </template>
  </section>
</template>
