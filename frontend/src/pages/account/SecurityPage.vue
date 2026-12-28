<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import { useToast } from '@nuxt/ui/composables'
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import { updateMe } from '@/entities/user/api'
import { newPasswordSchema, type NewPasswordFormValues } from '@/features/auth/model/schemas'
import { useSessionStore } from '@/features/auth/model/session'
import { normalizeApiError } from '@/shared/api/errors'
import { broadcastAuth } from '@/shared/utils/auth-broadcast'
import PageHeading from '@/shared/ui/PageHeading.vue'
import PasswordChecklist from '@/shared/ui/PasswordChecklist.vue'
import PasswordInput from '@/shared/ui/PasswordInput.vue'

const session = useSessionStore()
const router = useRouter()
const toast = useToast()

const state = reactive<NewPasswordFormValues>({
  password: '',
  confirmPassword: '',
})

const pending = ref(false)
const formError = ref<string | null>(null)

async function onSubmit(event: FormSubmitEvent<NewPasswordFormValues>): Promise<void> {
  if (pending.value) return
  pending.value = true
  formError.value = null

  try {
    await updateMe({ password: event.data.password })
    state.password = ''
    state.confirmPassword = ''

    try {
      await session.logout()
    } catch {
      session.clearSession()
      broadcastAuth('logout')
    }

    toast.add({
      title: 'Пароль изменён',
      description: 'Войдите снова с новым паролем.',
      color: 'success',
      icon: 'i-lucide-shield-check',
    })
    await router.replace({ name: 'login', query: { reason: 'password-changed' } })
  } catch (error) {
    const normalized = normalizeApiError(error)
    formError.value =
      normalized.status === 400
        ? 'Пароль не соответствует требованиям безопасности.'
        : normalized.message
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <div>
    <PageHeading
      eyebrow="Аккаунт"
      title="Безопасность"
      description="Обновите пароль. После сохранения текущая сессия завершится, и вы войдёте заново."
    />

    <div class="grid gap-5 xl:grid-cols-[minmax(0,1fr)_19rem]">
      <section class="rounded-2xl border border-default bg-default p-5 shadow-xs sm:p-6">
        <div class="mb-5 flex items-start gap-3.5">
          <span
            class="grid size-10 shrink-0 place-items-center rounded-xl bg-primary/10 text-primary"
          >
            <UIcon name="i-lucide-key-round" class="size-5" />
          </span>
          <div>
            <h2 class="text-base font-bold text-highlighted">Новый пароль</h2>
            <p class="mt-1 text-sm leading-6 text-muted">
              Используйте уникальный пароль, который не применяется на других сайтах.
            </p>
          </div>
        </div>

        <UForm
          :schema="newPasswordSchema"
          :state="state"
          class="space-y-5"
          :disabled="pending"
          @submit="onSubmit"
        >
          <UFormField label="Новый пароль" name="password" required>
            <PasswordInput
              v-model="state.password"
              autocomplete="new-password"
              placeholder="Придумайте новый пароль"
            />
          </UFormField>

          <PasswordChecklist :password="state.password" />

          <UFormField label="Повторите новый пароль" name="confirmPassword" required>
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

          <div class="flex justify-end border-t border-default pt-5">
            <UButton
              type="submit"
              size="lg"
              class="py-3"
              :loading="pending"
              icon="i-lucide-shield-check"
            >
              Сменить пароль и выйти
            </UButton>
          </div>
        </UForm>
      </section>

      <aside class="space-y-4">
        <div class="rounded-2xl border border-default bg-default p-5 shadow-xs">
          <div class="flex items-center gap-2.5">
            <UIcon name="i-lucide-shield-alert" class="size-5 text-primary" />
            <h2 class="text-sm font-bold text-highlighted">Как это работает</h2>
          </div>
          <ul class="mt-3 space-y-2.5 text-sm leading-6 text-muted">
            <li class="flex gap-2.5">
              <UIcon name="i-lucide-check" class="mt-1 size-4 shrink-0 text-success" />
              Новый пароль сразу начнёт действовать для следующих входов.
            </li>
            <li class="flex gap-2.5">
              <UIcon name="i-lucide-check" class="mt-1 size-4 shrink-0 text-success" />
              Текущая сессия в этом браузере будет завершена.
            </li>
            <li class="flex gap-2.5">
              <UIcon name="i-lucide-info" class="mt-1 size-4 shrink-0 text-muted" />
              Для входа потребуются новый пароль и одноразовый код.
            </li>
          </ul>
        </div>

        <UAlert
          color="neutral"
          variant="subtle"
          icon="i-lucide-lock-keyhole"
          title="Коды входа"
          description="Одноразовый код действует несколько минут. Не пересылайте его другим людям."
        />
      </aside>
    </div>
  </div>
</template>
