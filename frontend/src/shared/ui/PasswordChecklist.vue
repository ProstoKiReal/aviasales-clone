<script setup lang="ts">
import { computed } from 'vue'

import { PASSWORD_RULES } from '@/shared/utils/password'

const props = defineProps<{
  password: string
}>()

const rules = computed(() =>
  PASSWORD_RULES.map((rule) => ({
    ...rule,
    passed: rule.test(props.password),
  })),
)

const passedCount = computed(() => rules.value.filter((rule) => rule.passed).length)
</script>

<template>
  <div class="rounded-xl border border-default bg-elevated/50 p-3.5">
    <div class="mb-2.5 flex items-center justify-between gap-3">
      <p class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
        Требования к паролю
      </p>
      <span class="text-xs font-semibold text-muted" aria-live="polite">
        {{ passedCount }} / {{ rules.length }}
      </span>
    </div>
    <ul class="grid gap-2 sm:grid-cols-2" aria-label="Требования к паролю">
      <li
        v-for="rule in rules"
        :key="rule.id"
        class="flex items-start gap-2 text-xs leading-5 transition-colors"
        :class="rule.passed ? 'text-success' : 'text-muted'"
      >
        <UIcon
          :name="rule.passed ? 'i-lucide-circle-check' : 'i-lucide-circle'"
          class="mt-0.5 size-3.5 shrink-0"
          aria-hidden="true"
        />
        <span>{{ rule.label }}</span>
      </li>
    </ul>
  </div>
</template>
