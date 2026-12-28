<script setup lang="ts">
import NotificationHistoryList from '@/features/notifications/components/NotificationHistoryList.vue'
import PageHeading from '@/shared/ui/PageHeading.vue'
</script>

<template>
  <div>
    <PageHeading
      eyebrow="Аккаунт"
      title="История уведомлений"
      description="Журнал писем и сообщений, отправленных сервисом на ваш аккаунт. Содержимое кодов и писем здесь не показывается."
    >
      <template #actions>
        <UButton
          :to="{ name: 'notification-settings' }"
          color="neutral"
          variant="subtle"
          icon="i-lucide-settings-2"
        >
          Настроить уведомления
        </UButton>
      </template>
    </PageHeading>
    <NotificationHistoryList />
  </div>
</template>
