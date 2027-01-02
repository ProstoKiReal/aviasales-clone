// @vitest-environment node
import { http as mswHttp, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest'

import {
  deleteAvatar,
  getProfile,
  searchLocations,
  updateProfile,
  uploadAvatar,
} from '@/entities/user/api'
import { profileSchema } from '@/features/auth/model/schemas'

const API = 'http://localhost/api/v1/user-service/users'

const PROFILE = {
  user_id: '7c4e9a52-6f58-4e44-9e48-2f6e4f9a6d01',
  username: 'Анна',
  bio: 'Люблю путешествовать',
  location: 'Москва',
  avatar_url: null,
  created_at: '2026-01-10T10:00:00Z',
  updated_at: '2026-01-10T10:00:00Z',
}

const server = setupServer()

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())

describe('profile API', () => {
  it('loads and updates the current profile', async () => {
    server.use(
      mswHttp.get(`${API}/me/profile`, () => HttpResponse.json(PROFILE)),
      mswHttp.put(`${API}/me/profile`, async ({ request }) => {
        const payload = (await request.json()) as Record<string, unknown>
        return HttpResponse.json({ ...PROFILE, ...payload })
      }),
    )

    await expect(getProfile()).resolves.toEqual(PROFILE)
    await expect(
      updateProfile({ username: 'Анна Мария', bio: 'Новое био', location: 'Казань' }),
    ).resolves.toMatchObject({
      username: 'Анна Мария',
      bio: 'Новое био',
      location: 'Казань',
    })
  })

  it('uploads avatar as multipart form data and deletes it', async () => {
    let uploadedName = ''
    let uploadedType = ''
    let uploads = 0

    server.use(
      mswHttp.post(`${API}/me/avatar`, async ({ request }) => {
        const formData = await request.formData()
        const file = formData.get('file')
        if (file instanceof File) {
          uploadedName = file.name
          uploadedType = file.type
        }
        uploads += 1
        return HttpResponse.json({ ...PROFILE, avatar_url: 'https://s3.local/avatar.png' })
      }),
      mswHttp.delete(`${API}/me/avatar`, () => HttpResponse.json(PROFILE)),
    )

    const uploaded = await uploadAvatar(
      new File([new Uint8Array([0x89, 0x50, 0x4e, 0x47])], 'avatar.png', { type: 'image/png' }),
    )
    expect(uploaded.avatar_url).toBe('https://s3.local/avatar.png')
    expect(uploadedName).toBe('avatar.png')
    expect(uploadedType).toBe('image/png')
    expect(uploads).toBe(1)

    const deleted = await deleteAvatar()
    expect(deleted.avatar_url).toBeNull()
  })

  it('searches locations with query and limit', async () => {
    let receivedQuery = ''
    let receivedLimit = ''
    server.use(
      mswHttp.get(`${API}/locations/suggestions`, ({ request }) => {
        const url = new URL(request.url)
        receivedQuery = url.searchParams.get('query') ?? ''
        receivedLimit = url.searchParams.get('limit') ?? ''
        return HttpResponse.json([
          {
            label: 'Москва, Россия',
            name: 'Москва',
            region: 'Москва',
            country: 'Россия',
            latitude: 55.7558,
            longitude: 37.6173,
          },
        ])
      }),
    )

    const suggestions = await searchLocations('Москва', 7)

    expect(receivedQuery).toBe('Москва')
    expect(receivedLimit).toBe('7')
    expect(suggestions[0]?.label).toBe('Москва, Россия')
  })

  it('propagates server validation errors', async () => {
    server.use(
      mswHttp.post(`${API}/me/avatar`, () =>
        HttpResponse.json({ detail: 'Unsupported avatar content type' }, { status: 415 }),
      ),
    )

    await expect(
      uploadAvatar(new File(['text'], 'avatar.txt', { type: 'text/plain' })),
    ).rejects.toMatchObject({ status: 415 })
  })
})

describe('profileSchema', () => {
  it('accepts a valid profile form', () => {
    const result = profileSchema.safeParse({
      username: '  Анна  ',
      bio: 'Люблю путешествовать',
      location: 'Москва',
    })
    expect(result.success).toBe(true)
    if (result.success) {
      expect(result.data.username).toBe('Анна')
    }
  })

  it('rejects empty username and too long fields', () => {
    expect(profileSchema.safeParse({ username: ' ', bio: '', location: '' }).success).toBe(false)
    expect(
      profileSchema.safeParse({ username: 'Анна', bio: 'x'.repeat(501), location: '' }).success,
    ).toBe(false)
    expect(
      profileSchema.safeParse({ username: 'Анна', bio: '', location: 'x'.repeat(101) }).success,
    ).toBe(false)
  })
})
