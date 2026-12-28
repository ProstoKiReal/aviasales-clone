<script setup lang="ts">
import { ref } from 'vue'

withDefaults(
  defineProps<{
    id?: string
    placeholder?: string
    autocomplete?: string
    size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl'
    disabled?: boolean
  }>(),
  {
    id: undefined,
    placeholder: '••••••••',
    autocomplete: 'current-password',
    size: 'lg',
    disabled: false,
  },
)

const model = defineModel<string>({ required: true })
const visible = ref(false)
</script>

<template>
  <UInput
    :id="id"
    v-model="model"
    :type="visible ? 'text' : 'password'"
    :placeholder="placeholder"
    :autocomplete="autocomplete"
    :size="size"
    :disabled="disabled"
    class="w-full"
  >
    <template #trailing>
      <UButton
        type="button"
        color="neutral"
        variant="ghost"
        size="xs"
        :icon="visible ? 'i-lucide-eye-off' : 'i-lucide-eye'"
        :aria-label="visible ? 'Скрыть пароль' : 'Показать пароль'"
        :disabled="disabled"
        tabindex="-1"
        @click="visible = !visible"
      />
    </template>
  </UInput>
</template>
