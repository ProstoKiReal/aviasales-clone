export interface NotificationSettings {
  user_id: string
  email_enabled: boolean
  telegram_enabled: boolean
  telegram_linked: boolean
  telegram_chat_id: number | null
  categories: Record<string, boolean>
  created_at: string
  updated_at: string
}

export interface UpdateNotificationSettingsPayload {
  email_enabled?: boolean
  telegram_enabled?: boolean
  categories?: Record<string, boolean>
}

export interface TelegramLink {
  code: string
  bot_username: string
  link: string
  expires_at: string
}

export interface NotificationItem {
  id: string
  user_id: string
  type: string
  category: string
  channel: string
  recipient: string
  payload: Record<string, string>
  status: string
  error?: string
  created_at: string
}

export interface NotificationsPage {
  notifications: NotificationItem[]
  limit: number
  offset: number
}
