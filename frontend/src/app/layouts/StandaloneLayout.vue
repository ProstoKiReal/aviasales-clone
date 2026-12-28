<script setup lang="ts">
import AppLogo from '@/shared/ui/AppLogo.vue'
import ThemeToggle from '@/shared/ui/ThemeToggle.vue'
</script>

<template>
  <div class="app-backdrop relative flex min-h-screen flex-col bg-default">
    <header class="page-shell flex h-20 items-center justify-between">
      <AppLogo />
      <ThemeToggle />
    </header>
    <main class="flex flex-1 items-center justify-center px-4 pb-16">
      <div class="w-full max-w-lg">
        <RouterView />
      </div>
    </main>
  </div>
</template>
