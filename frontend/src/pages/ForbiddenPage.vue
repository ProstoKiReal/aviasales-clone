<script setup lang="ts">
import StatePanel from '@/shared/ui/StatePanel.vue'
</script>

<template>
  <section class="mx-auto max-w-2xl rounded-3xl border border-default bg-default shadow-card">
    <StatePanel
      icon="i-lucide-shield-ban"
      tone="warning"
      title="Доступ ограничен"
      description="Для этого раздела нужны права администратора. Если вам нужен доступ, обратитесь к владельцу аккаунта."
    >
      <UButton :to="{ name: 'account' }" icon="i-lucide-layout-dashboard">
        Вернуться в кабинет
      </UButton>
    </StatePanel>
  </section>
</template>
