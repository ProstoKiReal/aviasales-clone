<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import { useToast } from '@nuxt/ui/composables'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, reactive, ref } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'

import { updateMe } from '@/entities/user/api'
import { userKeys } from '@/entities/user/queries'
import { useSessionStore } from '@/features/auth/model/session'
import { profileSchema, type ProfileFormValues } from '@/features/auth/model/schemas'
import { normalizeApiError } from '@/shared/api/errors'
import { getInitials } from '@/shared/utils/format'
import PageHeading from '@/shared/ui/PageHeading.vue'

const session = useSessionStore()
const queryClient = useQueryClient()
const toast = useToast()

const user = computed(() => session.user)
const savedUsername = ref(user.value?.username ?? '')
const state = reactive<ProfileFormValues>({
  username: savedUsername.value,
})

const pending = ref(false)
const formError = ref<string | null>(null)
const dirty = computed(() => state.username.trim() !== savedUsername.value)

onBeforeRouteLeave(() => {
  if (!dirty.value || pending.value) return true
  return window.confirm('Изменения в профиле не сохранены. Всё равно покинуть страницу?')
})

function resetForm(): void {
  state.username = savedUsername.value
  formError.value = null
}

async function onSubmit(event: FormSubmitEvent<ProfileFormValues>): Promise<void> {
  if (pending.value || !user.value) return
  pending.value = true
  formError.value = null

  try {
    const updated = await updateMe({ username: event.data.username })
    session.setUser(updated)
    savedUsername.value = updated.username
    state.username = updated.username
    await queryClient.invalidateQueries({ queryKey: userKeys.all })
    toast.add({
      title: 'Профиль обновлён',
      description: 'Новое имя пользователя сохранено.',
      color: 'success',
      icon: 'i-lucide-check',
    })
  } catch (error) {
    const normalized = normalizeApiError(error)
    formError.value =
      normalized.status === 409
        ? 'Это имя или email уже заняты другим аккаунтом. Попробуйте другое имя.'
        : normalized.message
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <div v-if="user">
    <PageHeading
      eyebrow="Аккаунт"
      title="Профиль"
      description="Основные данные аккаунта. Имя пользователя можно изменить в любой момент."
    />

    <div class="grid gap-5 xl:grid-cols-[minmax(0,1fr)_18rem]">
      <section class="rounded-2xl border border-default bg-default p-5 shadow-xs sm:p-6">
        <UForm
          :schema="profileSchema"
          :state="state"
          class="space-y-5"
          :disabled="pending"
          @submit="onSubmit"
        >
          <UFormField label="Имя пользователя" name="username" required>
            <UInput
              v-model="state.username"
              autocomplete="username"
              size="lg"
              icon="i-lucide-user-round"
              class="w-full"
              maxlength="30"
            />
          </UFormField>

          <UFormField
            label="Email"
            name="email"
            help="Email используется для входа. Изменение адреса пока недоступно в интерфейсе."
          >
            <UInput
              :model-value="user.email"
              type="email"
              size="lg"
              icon="i-lucide-mail"
              class="w-full"
              disabled
              readonly
            />
          </UFormField>

          <div
            class="flex flex-col gap-3 rounded-xl border border-default bg-elevated/40 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between"
          >
            <div>
              <p class="text-sm font-semibold text-toned">Роль в системе</p>
              <p class="mt-0.5 text-xs text-muted">
                Назначается администратором и не редактируется в профиле.
              </p>
            </div>
            <UBadge :color="user.role === 'admin' ? 'primary' : 'neutral'" variant="subtle">
              {{ user.role === 'admin' ? 'Администратор' : 'Пользователь' }}
            </UBadge>
          </div>

          <UAlert
            v-if="formError"
            color="error"
            variant="subtle"
            icon="i-lucide-circle-alert"
            :title="formError"
            role="alert"
          />

          <div
            class="flex flex-col-reverse gap-2 border-t border-default pt-5 sm:flex-row sm:justify-end"
          >
            <UButton
              v-if="dirty"
              type="button"
              color="neutral"
              variant="subtle"
              :disabled="pending"
              @click="resetForm"
            >
              Отменить изменения
            </UButton>
            <UButton type="submit" :loading="pending" :disabled="!dirty" icon="i-lucide-save">
              Сохранить
            </UButton>
          </div>
        </UForm>
      </section>

      <aside class="h-fit rounded-2xl border border-default bg-default p-5 shadow-xs sm:p-6">
        <div class="flex items-center gap-3">
          <UAvatar
            :text="getInitials(user.username)"
            size="lg"
            class="bg-primary/10 font-bold text-primary"
          />
          <div class="min-w-0">
            <p class="truncate text-sm font-bold text-highlighted">{{ user.username }}</p>
            <p class="truncate text-xs text-muted">{{ user.email }}</p>
          </div>
        </div>
        <dl class="mt-5 space-y-3 border-t border-default pt-4 text-sm">
          <div>
            <dt class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              ID аккаунта
            </dt>
            <dd class="mt-1 break-all font-mono text-xs leading-5 text-toned">{{ user.id }}</dd>
          </div>
          <div>
            <dt class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Как входить
            </dt>
            <dd class="mt-1 text-sm leading-6 text-toned">Email, пароль и одноразовый код</dd>
          </div>
        </dl>
      </aside>
    </div>
  </div>
</template>
