<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { verifyEmail } from '@/features/auth/api/auth-api'
import { getVerifyEmailErrorMessage } from '@/features/auth/utils/auth-messages'
import StatePanel from '@/shared/ui/StatePanel.vue'

type VerificationState = 'loading' | 'success' | 'error'

const route = useRoute()
const status = ref<VerificationState>('loading')
const errorMessage = ref('')

function extractToken(value: unknown): string | null {
  if (typeof value !== 'string') return null
  const token = value.trim()
  const isUuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(token)
  return isUuid ? token : null
}

onMounted(async () => {
  const token = extractToken(route.query.token)
  if (!token) {
    status.value = 'error'
    errorMessage.value =
      'В ссылке нет корректного токена подтверждения. Проверьте, что адрес скопирован полностью.'
    return
  }

  try {
    const verified = await verifyEmail(token)
    if (!verified) throw new Error('Verification rejected')
    status.value = 'success'
  } catch (error) {
    status.value = 'error'
    errorMessage.value = getVerifyEmailErrorMessage(error)
  }
})
</script>

<template>
  <section class="rounded-3xl border border-default bg-default p-6 shadow-card sm:p-8">
    <div v-if="status === 'loading'" class="flex flex-col items-center py-12 text-center">
      <div class="mb-5 grid size-14 place-items-center rounded-2xl bg-primary/10 text-primary">
        <UIcon name="i-lucide-loader-circle" class="size-7 animate-spin" />
      </div>
      <h1 class="text-xl font-extrabold tracking-[-0.03em] text-highlighted">Подтверждаем почту</h1>
      <p class="mt-2 max-w-sm text-sm leading-6 text-muted">
        Проверяем ссылку. Обычно это занимает пару секунд.
      </p>
    </div>

    <StatePanel
      v-else-if="status === 'success'"
      icon="i-lucide-badge-check"
      tone="success"
      title="Почта подтверждена"
      description="Адрес привязан к аккаунту. Теперь можно войти в личный кабинет."
    >
      <UButton :to="{ name: 'login' }" size="lg" trailing-icon="i-lucide-arrow-right">
        Войти в аккаунт
      </UButton>
    </StatePanel>

    <StatePanel
      v-else
      icon="i-lucide-link-2-off"
      tone="error"
      title="Не удалось подтвердить почту"
      :description="errorMessage"
    >
      <UButton :to="{ name: 'login' }" size="lg" color="neutral" variant="subtle">
        Ко входу
      </UButton>
      <UButton :to="{ name: 'register' }" size="lg" variant="outline"> Новый аккаунт </UButton>
    </StatePanel>
  </section>
</template>
