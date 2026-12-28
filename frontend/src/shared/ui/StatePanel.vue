<script setup lang="ts">
withDefaults(
  defineProps<{
    icon?: string
    title: string
    description?: string
    tone?: 'neutral' | 'success' | 'error' | 'warning' | 'primary'
  }>(),
  {
    icon: 'i-lucide-inbox',
    description: undefined,
    tone: 'neutral',
  },
)

const toneClasses: Record<string, string> = {
  neutral: 'bg-elevated text-toned ring-default',
  success: 'bg-success/10 text-success ring-success/20',
  error: 'bg-error/10 text-error ring-error/20',
  warning: 'bg-warning/10 text-warning ring-warning/20',
  primary: 'bg-primary/10 text-primary ring-primary/20',
}
</script>

<template>
  <div class="flex flex-col items-center px-4 py-10 text-center sm:py-12">
    <div
      class="mb-4 grid size-14 place-items-center rounded-2xl ring-1"
      :class="toneClasses[tone]"
      aria-hidden="true"
    >
      <UIcon :name="icon" class="size-7" />
    </div>
    <h2 class="text-lg font-bold tracking-[-0.02em] text-highlighted">{{ title }}</h2>
    <p v-if="description" class="mt-2 max-w-md text-sm leading-6 text-muted">{{ description }}</p>
    <div v-if="$slots.default" class="mt-5 flex flex-wrap justify-center gap-2.5">
      <slot />
    </div>
  </div>
</template>
