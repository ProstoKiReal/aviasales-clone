<script setup lang="ts">
withDefaults(
  defineProps<{
    tone?: 'default' | 'light'
    compact?: boolean
  }>(),
  {
    tone: 'default',
    compact: false,
  },
)
</script>

<template>
  <RouterLink
    :to="{ name: 'home' }"
    class="group inline-flex items-center gap-2.5 rounded-xl no-underline outline-none"
    aria-label="AeroTrip — на главную"
  >
    <span
      class="grid size-10 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand-600 to-sky-400 shadow-[0_10px_24px_-10px_rgba(37,99,235,0.8)] transition-transform duration-200 group-hover:-rotate-3"
      aria-hidden="true"
    >
      <svg viewBox="0 0 32 32" class="size-6" fill="none">
        <path d="M4.5 18.6 27.5 8.5 18.7 27l-2.9-8.1L4.5 18.6Z" fill="white" />
        <path d="m15.8 18.9 11.7-10.4" stroke="#bfdbfe" stroke-width="2" stroke-linecap="round" />
        <circle cx="24.2" cy="23.2" r="2.7" fill="#fbbf24" />
      </svg>
    </span>
    <span v-if="!compact" class="flex flex-col leading-none">
      <span
        class="text-[1.08rem] font-extrabold tracking-[-0.03em]"
        :class="tone === 'light' ? 'text-white' : 'text-highlighted'"
      >
        AeroTrip
      </span>
      <span
        class="mt-1 text-[0.62rem] font-semibold uppercase tracking-[0.18em]"
        :class="tone === 'light' ? 'text-blue-200/75' : 'text-muted'"
      >
        личный кабинет
      </span>
    </span>
  </RouterLink>
</template>
