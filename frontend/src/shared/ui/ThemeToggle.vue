<script setup lang="ts">
import { useColorMode } from '@vueuse/core'
import { computed, watchEffect } from 'vue'

const colorMode = useColorMode({
  selector: 'html',
  attribute: 'class',
  storageKey: 'vueuse-color-scheme',
})

const isDark = computed(() => colorMode.value === 'dark')

function toggle(): void {
  colorMode.value = isDark.value ? 'light' : 'dark'
}

watchEffect(() => {
  if (typeof document === 'undefined') return
  document.documentElement.style.colorScheme = isDark.value ? 'dark' : 'light'
  document
    .querySelector('meta[name="theme-color"]')
    ?.setAttribute('content', isDark.value ? '#0a1424' : '#f5f7fb')
})
</script>

<template>
  <UButton
    color="neutral"
    variant="ghost"
    :icon="isDark ? 'i-lucide-sun' : 'i-lucide-moon'"
    :aria-label="isDark ? 'Включить светлую тему' : 'Включить тёмную тему'"
    :title="isDark ? 'Светлая тема' : 'Тёмная тема'"
    @click="toggle"
  />
</template>
