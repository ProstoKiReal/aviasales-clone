<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import { useToast } from '@nuxt/ui/composables'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'

import { deleteAvatar, searchLocations, updateProfile, uploadAvatar } from '@/entities/user/api'
import { profileKeys, useProfileQuery } from '@/entities/user/queries'
import type { LocationSuggestion, Profile } from '@/entities/user/types'
import { useSessionStore } from '@/features/auth/model/session'
import { profileSchema, type ProfileFormValues } from '@/features/auth/model/schemas'
import { validateAvatarFile } from '@/features/profile/utils/avatar'
import { normalizeApiError } from '@/shared/api/errors'
import { getInitials } from '@/shared/utils/format'
import PageHeading from '@/shared/ui/PageHeading.vue'

const session = useSessionStore()
const queryClient = useQueryClient()
const toast = useToast()

const user = computed(() => session.user)
const profileQuery = useProfileQuery(computed(() => Boolean(user.value)))
const profile = computed(() => profileQuery.data.value)
const displayName = computed(() => profile.value?.username ?? user.value?.username ?? '')

const fileInput = ref<HTMLInputElement | null>(null)
const saved = reactive<ProfileFormValues>({
  username: '',
  bio: '',
  location: '',
})
const state = reactive<ProfileFormValues>({
  username: '',
  bio: '',
  location: '',
})

const pending = ref(false)
const avatarPending = ref(false)
const formError = ref<string | null>(null)
const avatarError = ref<string | null>(null)

const locationFocused = ref(false)
const locationSuggestionsOpen = ref(false)
const locationSearching = ref(false)
const locationSearched = ref(false)
const locationSuggestionError = ref<string | null>(null)
const locationSuggestions = ref<LocationSuggestion[]>([])
let locationSearchTimer: ReturnType<typeof setTimeout> | undefined
let locationRequestId = 0
let locationBlurTimer: ReturnType<typeof setTimeout> | undefined
let selectedLocation: string | null = null

const showLocationSuggestions = computed(
  () => locationFocused.value && locationSuggestionsOpen.value && state.location.trim().length >= 2,
)

const dirty = computed(
  () =>
    state.username.trim() !== saved.username ||
    state.bio.trim() !== saved.bio ||
    state.location.trim() !== saved.location,
)

function applyProfile(nextProfile: Profile, resetState = true): void {
  queryClient.setQueryData(profileKeys.me, nextProfile)
  if (resetState) {
    saved.username = nextProfile.username
    saved.bio = nextProfile.bio
    saved.location = nextProfile.location ?? ''
    state.username = saved.username
    state.bio = saved.bio
    state.location = saved.location
  }
}

watch(
  profile,
  (nextProfile) => {
    if (nextProfile && !dirty.value) applyProfile(nextProfile)
  },
  { immediate: true },
)

onBeforeRouteLeave(() => {
  if (!dirty.value || pending.value || avatarPending.value) return true
  return window.confirm('Изменения в профиле не сохранены. Всё равно покинуть страницу?')
})

function resetForm(): void {
  state.username = saved.username
  state.bio = saved.bio
  state.location = saved.location
  formError.value = null
  closeLocationSuggestions()
}

function clearLocationSearch(): void {
  if (locationSearchTimer) clearTimeout(locationSearchTimer)
  locationRequestId += 1
  locationSuggestions.value = []
  locationSearching.value = false
  locationSearched.value = false
  locationSuggestionError.value = null
  locationSuggestionsOpen.value = false
}

async function loadLocationSuggestions(query: string): Promise<void> {
  const requestId = ++locationRequestId
  locationSearching.value = true
  locationSearched.value = false
  locationSuggestionError.value = null
  locationSuggestionsOpen.value = true

  try {
    const results = await searchLocations(query)
    if (requestId !== locationRequestId) return
    locationSuggestions.value = results
    locationSearched.value = true
  } catch (error) {
    if (requestId !== locationRequestId) return
    locationSuggestions.value = []
    locationSearched.value = true
    locationSuggestionError.value = normalizeApiError(error).message
  } finally {
    if (requestId === locationRequestId) locationSearching.value = false
  }
}

function scheduleLocationSearch(value: string): void {
  if (locationSearchTimer) clearTimeout(locationSearchTimer)
  const query = value.trim()
  if (query.length < 2) {
    clearLocationSearch()
    return
  }

  locationSuggestionsOpen.value = locationFocused.value
  if (!locationFocused.value) return

  locationSearchTimer = setTimeout(() => {
    void loadLocationSuggestions(query)
  }, 350)
}

function onLocationFocus(): void {
  if (locationBlurTimer) clearTimeout(locationBlurTimer)
  locationFocused.value = true
  const query = state.location.trim()
  if (query.length >= 2) {
    locationSuggestionsOpen.value = true
    if (!locationSearched.value) void loadLocationSuggestions(query)
  }
}

function closeLocationSuggestions(): void {
  locationSuggestionsOpen.value = false
}

function onLocationBlur(): void {
  locationFocused.value = false
  if (locationBlurTimer) clearTimeout(locationBlurTimer)
  locationBlurTimer = setTimeout(closeLocationSuggestions, 150)
}

function selectLocation(suggestion: LocationSuggestion): void {
  if (locationSearchTimer) clearTimeout(locationSearchTimer)
  locationSearchTimer = undefined
  locationRequestId += 1
  locationSearching.value = false
  selectedLocation = suggestion.label
  state.location = suggestion.label
  locationSuggestions.value = []
  locationSearched.value = false
  locationSuggestionsOpen.value = false
}

watch(
  () => state.location,
  (value) => {
    if (selectedLocation !== null && value === selectedLocation) {
      selectedLocation = null
      return
    }
    selectedLocation = null
    if (locationFocused.value) scheduleLocationSearch(value)
  },
)

onBeforeUnmount(() => {
  if (locationSearchTimer) clearTimeout(locationSearchTimer)
  if (locationBlurTimer) clearTimeout(locationBlurTimer)
})

function openFilePicker(): void {
  fileInput.value?.click()
}

async function onFileSelected(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  const validationError = validateAvatarFile(file)
  if (validationError) {
    avatarError.value = validationError
    input.value = ''
    return
  }

  avatarPending.value = true
  avatarError.value = null
  try {
    const updated = await uploadAvatar(file)
    applyProfile(updated, false)
    await queryClient.invalidateQueries({ queryKey: profileKeys.all })
    toast.add({
      title: 'Фото профиля обновлено',
      color: 'success',
      icon: 'i-lucide-check',
    })
  } catch (error) {
    avatarError.value = normalizeApiError(error).message
  } finally {
    avatarPending.value = false
    input.value = ''
  }
}

async function onRemoveAvatar(): Promise<void> {
  if (!profile.value?.avatar_url || avatarPending.value) return
  if (!window.confirm('Удалить фото профиля?')) return

  avatarPending.value = true
  avatarError.value = null
  try {
    const updated = await deleteAvatar()
    applyProfile(updated, false)
    await queryClient.invalidateQueries({ queryKey: profileKeys.all })
    toast.add({
      title: 'Фото профиля удалено',
      color: 'success',
      icon: 'i-lucide-trash-2',
    })
  } catch (error) {
    avatarError.value = normalizeApiError(error).message
  } finally {
    avatarPending.value = false
  }
}

async function onSubmit(event: FormSubmitEvent<ProfileFormValues>): Promise<void> {
  if (pending.value || !user.value) return
  pending.value = true
  formError.value = null

  try {
    const updated = await updateProfile({
      username: event.data.username,
      bio: event.data.bio,
      location: event.data.location,
    })
    applyProfile(updated)
    session.setUser({ ...user.value, username: updated.username })
    await queryClient.invalidateQueries({ queryKey: profileKeys.all })
    toast.add({
      title: 'Профиль обновлён',
      description: 'Изменения сохранены.',
      color: 'success',
      icon: 'i-lucide-check',
    })
  } catch (error) {
    const normalized = normalizeApiError(error)
    if (normalized.status === 400) {
      formError.value = 'Локация не найдена. Выберите вариант из подсказок.'
    } else if (normalized.status === 422) {
      formError.value = 'Проверьте длину имени, био и города.'
    } else {
      formError.value = normalized.message
    }
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <div v-if="user">
    <PageHeading
      eyebrow="Аккаунт"
      title="Профиль"
      description="Фото, имя пользователя, рассказ о себе и город. Эти данные видят другие пользователи."
    />

    <div class="grid gap-5 xl:grid-cols-[minmax(0,1fr)_18rem]">
      <section class="rounded-2xl border border-default bg-default p-5 shadow-xs sm:p-6">
        <div v-if="profileQuery.isPending.value" class="space-y-4" aria-busy="true">
          <USkeleton class="h-20 w-20 rounded-full" />
          <USkeleton class="h-10 w-full rounded-xl" />
          <USkeleton class="h-24 w-full rounded-xl" />
        </div>

        <UAlert
          v-else-if="profileQuery.isError.value"
          color="error"
          variant="subtle"
          icon="i-lucide-circle-alert"
          title="Не удалось загрузить профиль"
          :description="normalizeApiError(profileQuery.error.value).message"
        >
          <template #actions>
            <UButton color="neutral" variant="subtle" @click="profileQuery.refetch()">
              Повторить
            </UButton>
          </template>
        </UAlert>

        <UForm
          v-else
          :schema="profileSchema"
          :state="state"
          class="space-y-5"
          :disabled="pending || avatarPending"
          @submit="onSubmit"
        >
          <div class="flex flex-col gap-4 sm:flex-row sm:items-center">
            <UAvatar
              :src="profile?.avatar_url ?? undefined"
              :text="getInitials(displayName)"
              size="3xl"
              class="bg-gradient-to-br from-brand-600 to-sky-400 text-xl font-extrabold text-white"
            />
            <div class="space-y-2">
              <div class="flex flex-wrap gap-2">
                <input
                  ref="fileInput"
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  class="sr-only"
                  aria-label="Выбрать файл аватара"
                  :disabled="avatarPending"
                  @change="onFileSelected"
                />
                <UButton
                  type="button"
                  color="neutral"
                  variant="subtle"
                  icon="i-lucide-upload"
                  :loading="avatarPending"
                  @click="openFilePicker"
                >
                  Загрузить фото
                </UButton>
                <UButton
                  v-if="profile?.avatar_url"
                  type="button"
                  color="error"
                  variant="ghost"
                  icon="i-lucide-trash-2"
                  :disabled="avatarPending"
                  @click="onRemoveAvatar"
                >
                  Удалить фото
                </UButton>
              </div>
              <p class="text-xs text-muted">JPEG, PNG или WebP до 5 МБ.</p>
              <UAlert
                v-if="avatarError"
                color="error"
                variant="subtle"
                icon="i-lucide-circle-alert"
                :title="avatarError"
                role="alert"
              />
            </div>
          </div>

          <UFormField label="Имя пользователя" name="username" required>
            <UInput
              v-model="state.username"
              autocomplete="username"
              size="lg"
              icon="i-lucide-user-round"
              class="w-full"
              maxlength="30"
            />
          </UFormField>

          <UFormField label="О себе" name="bio" help="До 500 символов.">
            <UTextarea
              v-model="state.bio"
              :rows="4"
              autoresize
              placeholder="Расскажите о себе"
              class="w-full"
              maxlength="500"
            />
          </UFormField>

          <UFormField
            label="Город"
            name="location"
            help="Начните вводить название — появятся подсказки. До 100 символов."
          >
            <div class="relative" @focusin="onLocationFocus" @focusout="onLocationBlur">
              <UInput
                v-model="state.location"
                size="lg"
                icon="i-lucide-map-pin"
                :loading="locationSearching"
                class="w-full"
                maxlength="100"
                placeholder="Например, Москва"
                autocomplete="off"
                role="combobox"
                aria-autocomplete="list"
                :aria-expanded="showLocationSuggestions"
                aria-controls="location-suggestions"
                @keydown.esc="closeLocationSuggestions"
              />
              <div
                v-if="showLocationSuggestions"
                id="location-suggestions"
                role="listbox"
                aria-label="Подсказки локаций"
                class="absolute z-30 mt-1.5 w-full overflow-hidden rounded-xl border border-default bg-default shadow-lg"
              >
                <p v-if="locationSearching" class="px-3.5 py-3 text-sm text-muted">
                  Ищем подходящие места…
                </p>
                <p v-else-if="locationSuggestionError" class="px-3.5 py-3 text-sm text-error">
                  {{ locationSuggestionError }}
                </p>
                <template v-else-if="locationSuggestions.length > 0">
                  <button
                    v-for="suggestion in locationSuggestions"
                    :key="suggestion.label"
                    type="button"
                    role="option"
                    class="flex w-full items-start gap-2.5 border-0 bg-transparent px-3.5 py-2.5 text-left text-sm text-toned transition-colors hover:bg-elevated focus-visible:bg-elevated focus-visible:outline-none"
                    @mousedown.prevent="selectLocation(suggestion)"
                  >
                    <UIcon name="i-lucide-map-pin" class="mt-0.5 size-4 shrink-0 text-primary" />
                    <span>
                      <span class="block font-semibold text-highlighted">
                        {{ suggestion.name }}
                      </span>
                      <span class="block text-xs text-muted">
                        {{ suggestion.label }}
                      </span>
                    </span>
                  </button>
                </template>
                <p v-else-if="locationSearched" class="px-3.5 py-3 text-sm text-muted">
                  Ничего не найдено. Проверьте название города.
                </p>
              </div>
            </div>
          </UFormField>

          <UFormField
            label="Email"
            name="email"
            help="Email используется для входа. Изменение адреса пока недоступно в интерфейсе."
          >
            <UInput
              :model-value="user.email"
              type="email"
              size="lg"
              icon="i-lucide-mail"
              class="w-full"
              disabled
              readonly
            />
          </UFormField>

          <div
            class="flex flex-col gap-3 rounded-xl border border-default bg-elevated/40 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between"
          >
            <div>
              <p class="text-sm font-semibold text-toned">Роль в системе</p>
              <p class="mt-0.5 text-xs text-muted">
                Назначается администратором и не редактируется в профиле.
              </p>
            </div>
            <UBadge :color="user.role === 'admin' ? 'primary' : 'neutral'" variant="subtle">
              {{ user.role === 'admin' ? 'Администратор' : 'Пользователь' }}
            </UBadge>
          </div>

          <UAlert
            v-if="formError"
            color="error"
            variant="subtle"
            icon="i-lucide-circle-alert"
            :title="formError"
            role="alert"
          />

          <div
            class="flex flex-col-reverse gap-2 border-t border-default pt-5 sm:flex-row sm:justify-end"
          >
            <UButton
              v-if="dirty"
              type="button"
              color="neutral"
              variant="subtle"
              :disabled="pending"
              @click="resetForm"
            >
              Отменить изменения
            </UButton>
            <UButton type="submit" :loading="pending" :disabled="!dirty" icon="i-lucide-save">
              Сохранить
            </UButton>
          </div>
        </UForm>
      </section>

      <aside class="h-fit rounded-2xl border border-default bg-default p-5 shadow-xs sm:p-6">
        <div class="flex items-center gap-3">
          <UAvatar
            :src="profile?.avatar_url ?? undefined"
            :text="getInitials(displayName)"
            size="lg"
            class="bg-primary/10 font-bold text-primary"
          />
          <div class="min-w-0">
            <p class="truncate text-sm font-bold text-highlighted">{{ displayName }}</p>
            <p class="truncate text-xs text-muted">{{ user.email }}</p>
          </div>
        </div>
        <p
          v-if="profile?.bio"
          class="mt-4 border-t border-default pt-4 text-sm leading-6 text-toned"
        >
          {{ profile.bio }}
        </p>
        <dl class="mt-5 space-y-3 border-t border-default pt-4 text-sm">
          <div v-if="profile?.location">
            <dt class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Город</dt>
            <dd class="mt-1 text-sm text-toned">{{ profile.location }}</dd>
          </div>
          <div>
            <dt class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              ID аккаунта
            </dt>
            <dd class="mt-1 break-all font-mono text-xs leading-5 text-toned">{{ user.id }}</dd>
          </div>
          <div>
            <dt class="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Как входить
            </dt>
            <dd class="mt-1 text-sm leading-6 text-toned">Email, пароль и одноразовый код</dd>
          </div>
        </dl>
      </aside>
    </div>
  </div>
</template>
