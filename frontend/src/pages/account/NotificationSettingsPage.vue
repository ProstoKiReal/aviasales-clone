<script setup lang="ts">
import NotificationSettingsPanel from '@/features/notifications/components/NotificationSettingsPanel.vue'
import PageHeading from '@/shared/ui/PageHeading.vue'
</script>

<template>
  <div>
    <PageHeading
      eyebrow="Аккаунт"
      title="Уведомления"
      description="Выберите каналы доставки и привяжите Telegram, чтобы получать важные сообщения удобным способом."
    />
    <NotificationSettingsPanel />
  </div>
</template>
