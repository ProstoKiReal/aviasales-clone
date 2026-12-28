import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'

import {
  createTelegramLink,
  getNotificationSettings,
  listNotifications,
  updateNotificationSettings,
} from './api'
import type { UpdateNotificationSettingsPayload } from './types'

export const HISTORY_PAGE_SIZE = 10

export const notificationKeys = {
  all: ['notifications'] as const,
  settings: ['notifications', 'settings'] as const,
  history: () => ['notifications', 'history'] as const,
}

export function useNotificationSettingsQuery() {
  return useQuery({
    queryKey: notificationKeys.settings,
    queryFn: getNotificationSettings,
  })
}

export function useUpdateNotificationSettingsMutation() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: UpdateNotificationSettingsPayload) => updateNotificationSettings(payload),
    onSuccess: (settings) => {
      queryClient.setQueryData(notificationKeys.settings, settings)
    },
  })
}

export function useTelegramLinkMutation() {
  return useMutation({
    mutationFn: createTelegramLink,
  })
}

export function useNotificationHistoryQuery() {
  return useInfiniteQuery({
    queryKey: notificationKeys.history(),
    queryFn: ({ pageParam }) => listNotifications({ limit: HISTORY_PAGE_SIZE, offset: pageParam }),
    initialPageParam: 0,
    getNextPageParam: (lastPage) => {
      if (lastPage.notifications.length === 0) return undefined
      if (lastPage.notifications.length < lastPage.limit) return undefined
      return lastPage.offset + lastPage.limit
    },
  })
}
