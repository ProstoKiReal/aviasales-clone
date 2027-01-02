export type UserRole = 'user' | 'admin'

export interface User {
  id: string
  username: string
  email: string
  role: UserRole
  email_verified: boolean
}

export interface UpdateUserPayload {
  username?: string
  email?: string
  password?: string
}

export interface Profile {
  user_id: string
  username: string
  bio: string
  location: string | null
  avatar_url: string | null
  created_at: string
  updated_at: string
}

export interface UpdateProfilePayload {
  username?: string
  bio?: string
  location?: string
}

export interface LocationSuggestion {
  label: string
  name: string
  region: string | null
  country: string | null
  latitude: number
  longitude: number
}
