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
