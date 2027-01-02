import { useQuery } from '@tanstack/vue-query'
import { computed, type MaybeRefOrGetter, toValue } from 'vue'

import { getProfile, getUserById, getUsers } from './api'

export const userKeys = {
  all: ['users'] as const,
  list: ['users', 'list'] as const,
  detail: (id: string) => ['users', 'detail', id] as const,
}

export const profileKeys = {
  all: ['profile'] as const,
  me: ['profile', 'me'] as const,
}

export function useProfileQuery(enabled: MaybeRefOrGetter<boolean> = true) {
  return useQuery({
    queryKey: profileKeys.me,
    queryFn: getProfile,
    enabled: computed(() => toValue(enabled)),
  })
}

export function useUsersQuery(enabled: MaybeRefOrGetter<boolean> = true) {
  return useQuery({
    queryKey: userKeys.list,
    queryFn: getUsers,
    enabled: computed(() => toValue(enabled)),
  })
}

export function useUserQuery(
  id: MaybeRefOrGetter<string>,
  enabled: MaybeRefOrGetter<boolean> = true,
) {
  return useQuery({
    queryKey: computed(() => userKeys.detail(toValue(id))),
    queryFn: () => getUserById(toValue(id)),
    enabled: computed(() => toValue(enabled) && Boolean(toValue(id))),
  })
}
