import { expect, test, type Page, type Route } from '@playwright/test'

type Role = 'user' | 'admin'

const USER_ID = '7c4e9a52-6f58-4e44-9e48-2f6e4f9a6d01'
const OTHER_ID = '45b2a84f-3a9c-4ab7-9a4e-19f5a2c53d77'

function json(route: Route, body: unknown, status = 200) {
  return route.fulfill({
    status,
    contentType: 'application/json',
    body: JSON.stringify(body),
  })
}

async function mockApi(
  page: Page,
  options: { role?: Role; authenticated?: boolean; emailVerified?: boolean } = {},
) {
  const role = options.role ?? 'user'
  let authenticated = options.authenticated ?? false
  const state = { resendVerificationCalls: 0, avatarUploads: 0, profileUpdates: 0 }

  const currentUser = {
    id: role === 'admin' ? OTHER_ID : USER_ID,
    username: 'Анна',
    email: 'anna@example.com',
    role,
    email_verified: options.emailVerified ?? true,
  }
  let currentProfile = {
    user_id: currentUser.id,
    username: currentUser.username,
    bio: '',
    location: null as string | null,
    avatar_url: null as string | null,
    created_at: '2026-01-10T10:00:00Z',
    updated_at: '2026-01-10T10:00:00Z',
  }
  const users = [
    currentUser,
    {
      id: USER_ID,
      username: 'Иван Петров',
      email: 'ivan@example.com',
      role: 'user',
      email_verified: true,
    },
  ]

  let settings = {
    user_id: currentUser.id,
    email_enabled: true,
    telegram_enabled: false,
    telegram_linked: false,
    telegram_chat_id: null,
    categories: { auth: true },
    created_at: '2026-01-10T10:00:00Z',
    updated_at: '2026-01-10T10:00:00Z',
  }

  await page.route('**/api/v1/**', async (route) => {
    const request = route.request()
    const url = new URL(request.url())
    const path = url.pathname.replace(/^\/api\/v1/, '')
    const method = request.method()

    if (path === '/user-service/users/register' && method === 'POST') {
      const payload = request.postDataJSON() as { username: string; email: string }
      return json(
        route,
        {
          id: USER_ID,
          username: payload.username,
          email: payload.email,
          role: 'user',
          email_verified: false,
        },
        201,
      )
    }
    if (path === '/user-service/users/login' && method === 'POST') {
      return json(route, { access_token: 'otp-pending-token' })
    }
    if (path === '/user-service/users/verify-email' && method === 'POST') {
      return json(route, true)
    }
    if (path === '/user-service/users/check-code' && method === 'POST') {
      authenticated = true
      return json(route, { message: 'Login success' })
    }
    if (path === '/user-service/users/resend-otp' && method === 'POST') {
      return authenticated ? json(route, true) : json(route, { detail: 'expired' }, 401)
    }
    if (path === '/user-service/users/resend-verification' && method === 'POST') {
      if (!authenticated) return json(route, { detail: 'unauthorized' }, 401)
      state.resendVerificationCalls += 1
      return json(route, true)
    }
    if (path === '/user-service/users/refresh' && method === 'POST') {
      return authenticated
        ? json(route, { message: 'refreshed' })
        : json(route, { detail: 'invalid refresh' }, 401)
    }
    if (path === '/user-service/users/logout' && method === 'POST') {
      authenticated = false
      return json(route, { message: 'Logout success' })
    }
    if (path === '/user-service/users/me' && method === 'GET') {
      return authenticated ? json(route, currentUser) : json(route, { detail: 'unauthorized' }, 401)
    }
    if (path === '/user-service/users/me' && method === 'PUT') {
      return authenticated ? json(route, currentUser) : json(route, { detail: 'unauthorized' }, 401)
    }
    if (path === '/user-service/users/me/profile' && method === 'GET') {
      return authenticated
        ? json(route, currentProfile)
        : json(route, { detail: 'unauthorized' }, 401)
    }
    if (path === '/user-service/users/locations/suggestions' && method === 'GET') {
      if (!authenticated) return json(route, { detail: 'unauthorized' }, 401)
      const query = (url.searchParams.get('query') ?? '').trim().toLowerCase()
      const locations = [
        {
          label: 'Москва, Россия',
          name: 'Москва',
          region: 'Москва',
          country: 'Россия',
          latitude: 55.7558,
          longitude: 37.6173,
        },
        {
          label: 'Санкт-Петербург, Россия',
          name: 'Санкт-Петербург',
          region: 'Санкт-Петербург',
          country: 'Россия',
          latitude: 59.9343,
          longitude: 30.3351,
        },
      ]
      return json(
        route,
        locations.filter((location) => location.name.toLowerCase().startsWith(query)),
      )
    }
    if (path === '/user-service/users/me/profile' && method === 'PUT') {
      if (!authenticated) return json(route, { detail: 'unauthorized' }, 401)
      const payload = request.postDataJSON() as Partial<typeof currentProfile>
      state.profileUpdates += 1
      currentProfile = {
        ...currentProfile,
        ...payload,
        username: payload.username ?? currentProfile.username,
        bio: payload.bio ?? currentProfile.bio,
        location: payload.location === '' ? null : (payload.location ?? currentProfile.location),
        updated_at: '2026-01-10T10:05:00Z',
      }
      currentUser.username = currentProfile.username
      return json(route, currentProfile)
    }
    if (path === '/user-service/users/me/avatar' && method === 'POST') {
      if (!authenticated) return json(route, { detail: 'unauthorized' }, 401)
      state.avatarUploads += 1
      currentProfile = {
        ...currentProfile,
        avatar_url:
          'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAFgwJ/lwTk5QAAAABJRU5ErkJggg==',
      }
      return json(route, currentProfile)
    }
    if (path === '/user-service/users/me/avatar' && method === 'DELETE') {
      if (!authenticated) return json(route, { detail: 'unauthorized' }, 401)
      currentProfile = { ...currentProfile, avatar_url: null }
      return json(route, currentProfile)
    }
    if (path === '/user-service/users/' && method === 'GET') {
      if (!authenticated) return json(route, { detail: 'unauthorized' }, 401)
      if (role !== 'admin') return json(route, { detail: 'forbidden' }, 403)
      return json(route, users)
    }
    if (path.startsWith('/user-service/users/') && method === 'GET') {
      if (!authenticated) return json(route, { detail: 'unauthorized' }, 401)
      const id = path.split('/').pop()
      const user = users.find((item) => item.id === id)
      return user ? json(route, user) : json(route, { detail: 'not found' }, 404)
    }
    if (path === '/notification-service/notifications/settings' && method === 'GET') {
      return authenticated ? json(route, settings) : json(route, { detail: 'unauthorized' }, 401)
    }
    if (path === '/notification-service/notifications/settings' && method === 'PATCH') {
      const payload = request.postDataJSON() as Record<string, unknown>
      settings = { ...settings, ...payload }
      return json(route, settings)
    }
    if (path === '/notification-service/notifications/telegram/link' && method === 'POST') {
      return json(
        route,
        { error: { code: 'telegram_not_configured', message: 'not configured' } },
        503,
      )
    }
    if (path === '/notification-service/notifications' && method === 'GET') {
      const offset = Number(url.searchParams.get('offset') ?? '0')
      return json(route, {
        notifications:
          offset > 0
            ? []
            : [
                {
                  id: 'n-1',
                  user_id: currentUser.id,
                  type: 'email_verification',
                  category: 'auth',
                  channel: 'email',
                  recipient: currentUser.email,
                  payload: { secret: 'must-not-be-rendered' },
                  status: 'sent',
                  created_at: '2026-01-10T10:05:00Z',
                },
                {
                  id: 'n-2',
                  user_id: currentUser.id,
                  type: 'otp',
                  category: 'auth',
                  channel: 'telegram',
                  recipient: 'chat:123',
                  payload: { otp_code: '123456' },
                  status: 'skipped',
                  created_at: '2026-01-10T10:01:00Z',
                },
              ],
        limit: 10,
        offset,
      })
    }

    return json(route, { detail: 'not mocked' }, 404)
  })

  return state
}

test('login through OTP, account overview, dark theme and logout', async ({ page }) => {
  await mockApi(page)
  await page.goto('/')

  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByRole('heading', { name: 'С возвращением' })).toBeVisible()

  await page.locator('input[type="email"]').fill('anna@example.com')
  await page.locator('input[autocomplete="current-password"]').fill('Travel2026!')
  await page.getByRole('button', { name: 'Получить код' }).click()

  await expect(page).toHaveURL(/\/login\/otp/)
  await expect(page.getByRole('heading', { name: 'Введите код' })).toBeVisible()
  await page.locator('input[inputmode="numeric"]').fill('123456')
  await page.getByRole('button', { name: 'Войти', exact: true }).click()

  await expect(page).toHaveURL(/\/account$/)
  await expect(page.getByRole('heading', { name: 'Здравствуйте, Анна!' })).toBeVisible()
  await expect(page.getByText('anna@example.com').first()).toBeVisible()

  await page.getByRole('button', { name: 'Включить тёмную тему' }).click()
  await expect(page.locator('html')).toHaveClass(/dark/)

  await page.getByRole('button', { name: 'Меню пользователя Анна' }).click()
  await page.getByRole('menuitem', { name: 'Выйти' }).click()

  await expect(page).toHaveURL(/\/login$/)
})

test('notification settings, telegram disabled state and safe history', async ({ page }) => {
  await mockApi(page, { authenticated: true })
  await page.goto('/account/notifications')

  await expect(page.getByRole('heading', { name: 'Уведомления', exact: true })).toBeVisible()
  await expect(page.getByRole('switch', { name: 'Уведомления по email' })).toBeChecked()
  await expect(page.getByRole('switch', { name: 'Уведомления в Telegram' })).toBeDisabled()
  await expect(page.getByRole('switch', { name: 'Категория Вход и безопасность' })).toBeDisabled()
  await expect(page.getByRole('button', { name: 'Привязать Telegram' })).toBeVisible()

  await page.getByRole('link', { name: 'История' }).click()
  await expect(page).toHaveURL(/\/account\/notifications\/history$/)
  await expect(page.getByRole('heading', { name: 'История уведомлений' })).toBeVisible()
  await expect(page.getByText('Подтверждение почты')).toBeVisible()
  await expect(page.getByText('Код входа')).toBeVisible()
  await expect(page.getByText('123456')).toHaveCount(0)
  await expect(page.getByText('must-not-be-rendered')).toHaveCount(0)
})

test('regular user is redirected from admin area, admin can open a user card', async ({ page }) => {
  await mockApi(page, { authenticated: true, role: 'user' })
  await page.goto('/admin/users')
  await expect(page).toHaveURL(/\/forbidden$/)
  await expect(page.getByRole('heading', { name: 'Доступ ограничен' })).toBeVisible()
})

test('admin sees users table and opens a user card', async ({ page }) => {
  await mockApi(page, { authenticated: true, role: 'admin' })
  await page.goto('/admin/users')

  await expect(page.getByRole('heading', { name: 'Пользователи', exact: true })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Иван Петров' })).toBeVisible()

  await page.getByRole('link', { name: 'Иван Петров' }).click()
  await expect(page).toHaveURL(new RegExp(`/admin/users/${USER_ID}$`))
  await expect(page.locator('h1')).toHaveText('Иван Петров')
  await expect(page.getByText('ivan@example.com').first()).toBeVisible()
})

test('registration shows the email step and verification link confirms the account', async ({
  page,
}) => {
  await mockApi(page)
  await page.goto('/register')

  await page.locator('input[autocomplete="username"]').fill('Новый путешественник')
  await page.locator('input[type="email"]').fill('new@example.com')
  const passwords = page.locator('input[autocomplete="new-password"]')
  await passwords.nth(0).fill('Travel2026!')
  await passwords.nth(1).fill('Travel2026!')
  await page.getByRole('button', { name: 'Зарегистрироваться' }).click()

  await expect(page.getByRole('heading', { name: 'Проверьте почту' })).toBeVisible()
  await expect(page.getByText(/new@example\.com/)).toBeVisible()

  await page.goto(`/verify-email?token=${USER_ID}`)
  await expect(page.getByRole('heading', { name: 'Почта подтверждена' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Войти в аккаунт' })).toBeVisible()
})

test('telegram link modal reports a server configuration error', async ({ page }) => {
  await mockApi(page, { authenticated: true })
  await page.goto('/account/notifications')

  await page.getByRole('button', { name: 'Привязать Telegram' }).click()
  await expect(page.getByText('Ссылка не создана')).toBeVisible()
  await expect(page.getByText(/не настроена на сервере/)).toBeVisible()
})

test('unknown route renders the 404 page', async ({ page }) => {
  await mockApi(page)
  await page.goto('/this-page-does-not-exist')
  await expect(page.getByRole('heading', { name: 'Такой страницы нет' })).toBeVisible()
  await expect(page.getByText('404', { exact: true })).toBeVisible()
})

test('unverified email shows a popup and a persistent resend action in the account', async ({
  page,
}) => {
  const state = await mockApi(page, { authenticated: true, emailVerified: false })
  await page.goto('/account')

  const dialog = page.getByRole('dialog')
  await expect(dialog).toBeVisible()
  await expect(dialog.getByText('Остался один шаг')).toBeVisible()
  await expect(dialog.getByText(/anna@example\.com/).first()).toBeVisible()

  await dialog.getByRole('button', { name: 'Позже' }).click()
  await expect(dialog).toBeHidden()

  const banner = page.getByRole('status').filter({ hasText: 'Почта не подтверждена' })
  await expect(banner).toBeVisible()
  await expect(page.getByText('Почта подтверждена', { exact: true })).toHaveCount(0)

  await banner.getByRole('button', { name: 'Подтвердить почту' }).click()
  await expect(page.getByText('Письмо отправлено', { exact: true })).toBeVisible()
  await expect(banner.getByText(/Письмо со ссылкой отправлено на/)).toBeVisible()
  await expect(banner.getByRole('button', { name: /Повторить через/ })).toBeDisabled()
  expect(state.resendVerificationCalls).toBe(1)
})

test('verified email has no verification popup or banner', async ({ page }) => {
  await mockApi(page, { authenticated: true, emailVerified: true })
  await page.goto('/account')

  await expect(page.getByRole('heading', { name: 'Здравствуйте, Анна!' })).toBeVisible()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page.getByText('Почта не подтверждена', { exact: true })).toHaveCount(0)
  await expect(page.getByText('Почта подтверждена', { exact: true })).toBeVisible()
})

test('profile page updates bio, location and avatar', async ({ page }) => {
  const state = await mockApi(page, { authenticated: true })
  page.on('dialog', (dialog) => void dialog.accept())

  await page.goto('/account/profile')
  await expect(page.getByRole('heading', { name: 'Профиль', exact: true })).toBeVisible()

  const usernameInput = page.locator('input[autocomplete="username"]')
  await expect(usernameInput).toHaveValue('Анна')
  await usernameInput.fill('Анна Мария')
  const bioInput = page.getByPlaceholder('Расскажите о себе')
  await bioInput.fill('Люблю путешествовать')
  const locationInput = page.getByPlaceholder('Например, Москва')
  await locationInput.fill('Моск')
  await expect(page.getByRole('option', { name: /Москва, Россия/ })).toBeVisible()
  await page.getByRole('option', { name: /Москва, Россия/ }).click()
  await expect(locationInput).toHaveValue('Москва, Россия')
  await page.waitForTimeout(500)
  await expect(page.getByRole('option', { name: /Москва, Россия/ })).toHaveCount(0)

  await page.getByRole('button', { name: 'Сохранить' }).click()
  await expect(page.getByText('Профиль обновлён', { exact: true }).last()).toBeVisible()
  await expect(page.getByText('Люблю путешествовать')).toBeVisible()
  await expect(page.getByText('Москва, Россия')).toBeVisible()
  expect(state.profileUpdates).toBe(1)

  await bioInput.fill('Черновик био')
  await page.getByLabel('Выбрать файл аватара').setInputFiles({
    name: 'avatar.png',
    mimeType: 'image/png',
    buffer: Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
  })
  await expect(page.getByRole('button', { name: 'Удалить фото' })).toBeVisible()
  await expect(bioInput).toHaveValue('Черновик био')
  expect(state.avatarUploads).toBe(1)

  await page.getByRole('button', { name: 'Удалить фото' }).click()
  await expect(page.getByRole('button', { name: 'Удалить фото' })).toHaveCount(0)
})

test('profile page rejects unsupported avatar file on the client', async ({ page }) => {
  const state = await mockApi(page, { authenticated: true })
  await page.goto('/account/profile')

  await page.getByLabel('Выбрать файл аватара').setInputFiles({
    name: 'avatar.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('not image'),
  })

  await expect(page.getByText('Поддерживаются только изображения JPEG, PNG и WebP.')).toBeVisible()
  expect(state.avatarUploads).toBe(0)
})
