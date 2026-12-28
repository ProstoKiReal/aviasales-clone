<script setup lang="ts">
import AppFooter from '@/shared/ui/AppFooter.vue'
import AppHeader from '@/shared/ui/AppHeader.vue'
</script>

<template>
  <div class="app-backdrop flex min-h-screen flex-col bg-default">
    <AppHeader />
    <main class="page-shell flex-1 py-6 sm:py-8">
      <RouterView v-slot="{ Component, route }">
        <Transition name="page" mode="out-in">
          <component :is="Component" :key="route.path" />
        </Transition>
      </RouterView>
    </main>
    <AppFooter />
  </div>
</template>
