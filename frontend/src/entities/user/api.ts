import { http } from '@/shared/api/http'
import type {
  LocationSuggestion,
  Profile,
  UpdateProfilePayload,
  UpdateUserPayload,
  User,
} from './types'

export async function getMe(): Promise<User> {
  const { data } = await http.get<User>('/user-service/users/me')
  return data
}

export async function updateMe(payload: UpdateUserPayload): Promise<User> {
  const { data } = await http.put<User>('/user-service/users/me', payload)
  return data
}

export async function getProfile(): Promise<Profile> {
  const { data } = await http.get<Profile>('/user-service/users/me/profile')
  return data
}

export async function updateProfile(payload: UpdateProfilePayload): Promise<Profile> {
  const { data } = await http.put<Profile>('/user-service/users/me/profile', payload)
  return data
}

export async function uploadAvatar(file: File): Promise<Profile> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await http.post<Profile>('/user-service/users/me/avatar', formData)
  return data
}

export async function deleteAvatar(): Promise<Profile> {
  const { data } = await http.delete<Profile>('/user-service/users/me/avatar')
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

export async function searchLocations(query: string, limit = 5): Promise<LocationSuggestion[]> {
  const { data } = await http.get<LocationSuggestion[]>(
    '/user-service/users/locations/suggestions',
    { params: { query, limit } },
  )
  return data
}
