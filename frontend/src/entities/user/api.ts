import { http } from '@/shared/api/http'
import type { UpdateUserPayload, User } from './types'

export async function getMe(): Promise<User> {
  const { data } = await http.get<User>('/user-service/users/me')
  return data
}

export async function updateMe(payload: UpdateUserPayload): Promise<User> {
  const { data } = await http.put<User>('/user-service/users/me', payload)
  return data
}

export async function getUsers(): Promise<User[]> {
  const { data } = await http.get<User[]>('/user-service/users/')
  return data
}

export async function getUserById(id: string): Promise<User> {
  const { data } = await http.get<User>(`/user-service/users/${encodeURIComponent(id)}`)
  return data
}
