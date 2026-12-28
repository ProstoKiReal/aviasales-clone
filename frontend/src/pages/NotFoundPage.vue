<script setup lang="ts">
import StatePanel from '@/shared/ui/StatePanel.vue'
</script>

<template>
  <section class="rounded-3xl border border-default bg-default p-4 shadow-card sm:p-6">
    <p class="text-center text-7xl font-extrabold tracking-[-0.06em] text-primary/20 sm:text-8xl">
      404
    </p>
    <StatePanel
      class="-mt-4"
      icon="i-lucide-map-pinned"
      title="Такой страницы нет"
      description="Возможно, ссылка устарела или в адресе опечатка. Вернитесь в личный кабинет или начните с главной."
    >
      <UButton :to="{ name: 'home' }" icon="i-lucide-house">На главную</UButton>
      <UButton :to="{ name: 'account' }" color="neutral" variant="subtle">
        В личный кабинет
      </UButton>
    </StatePanel>
  </section>
</template>
