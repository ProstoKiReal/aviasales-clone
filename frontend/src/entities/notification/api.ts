import { http } from '@/shared/api/http'
import type {
  NotificationSettings,
  NotificationsPage,
  TelegramLink,
  UpdateNotificationSettingsPayload,
} from './types'

const BASE_PATH = '/notification-service/notifications'

export async function getNotificationSettings(): Promise<NotificationSettings> {
  const { data } = await http.get<NotificationSettings>(`${BASE_PATH}/settings`)
  return data
}

export async function updateNotificationSettings(
  payload: UpdateNotificationSettingsPayload,
): Promise<NotificationSettings> {
  const { data } = await http.patch<NotificationSettings>(`${BASE_PATH}/settings`, payload)
  return data
}

export async function createTelegramLink(): Promise<TelegramLink> {
  const { data } = await http.post<TelegramLink>(`${BASE_PATH}/telegram/link`)
  return data
}

export async function listNotifications(params: {
  limit: number
  offset: number
}): Promise<NotificationsPage> {
  const { data } = await http.get<NotificationsPage>(BASE_PATH, { params })
  return data
}
