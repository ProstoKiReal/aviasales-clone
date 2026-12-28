import { delay, http as mswHttp, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import { getMe } from '@/entities/user/api'
import {
  markSessionFresh,
  resetSessionFreshness,
  setSessionExpiredHandler,
  startBackgroundSessionRefresh,
} from '@/shared/api/http'

const API = 'http://localhost/api/v1/user-service/users'
const USER = {
  id: '7c4e9a52-6f58-4e44-9e48-2f6e4f9a6d01',
  username: 'Анна',
  email: 'anna@example.com',
  role: 'user',
  email_verified: true,
}

const server = setupServer()

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }))
afterEach(() => {
  server.resetHandlers()
  setSessionExpiredHandler(null)
})
afterAll(() => server.close())

describe('HTTP session refresh', () => {
  it('shares one refresh request between concurrent 401 responses', async () => {
    let refreshCount = 0
    let refreshed = false

    server.use(
      mswHttp.post(`${API}/refresh`, async () => {
        refreshCount += 1
        await delay(20)
        refreshed = true
        return new HttpResponse(null, { status: 200 })
      }),
      mswHttp.get(`${API}/me`, () => {
        if (!refreshed) return HttpResponse.json({ detail: 'expired' }, { status: 401 })
        return HttpResponse.json(USER)
      }),
    )

    const [first, second] = await Promise.all([getMe(), getMe()])

    expect(refreshCount).toBe(1)
    expect(first).toEqual(USER)
    expect(second).toEqual(USER)
  })

  it('notifies about an expired session once when refresh fails', async () => {
    let refreshCount = 0
    const expired = vi.fn()
    setSessionExpiredHandler(expired)

    server.use(
      mswHttp.post(`${API}/refresh`, () => {
        refreshCount += 1
        return HttpResponse.json({ detail: 'invalid refresh' }, { status: 401 })
      }),
      mswHttp.get(`${API}/me`, () => HttpResponse.json({ detail: 'expired' }, { status: 401 })),
    )

    const results = await Promise.allSettled([getMe(), getMe()])

    expect(results.every((result) => result.status === 'rejected')).toBe(true)
    expect(refreshCount).toBe(1)
    expect(expired).toHaveBeenCalledTimes(1)
  })

  it('does not loop when a retried request is still unauthorized', async () => {
    let refreshCount = 0

    server.use(
      mswHttp.post(`${API}/refresh`, () => {
        refreshCount += 1
        return new HttpResponse(null, { status: 200 })
      }),
      mswHttp.get(`${API}/me`, () => HttpResponse.json({ detail: 'expired' }, { status: 401 })),
    )

    await expect(getMe()).rejects.toMatchObject({ status: 401 })
    expect(refreshCount).toBe(1)
  })
})

describe('background session refresh', () => {
  afterEach(() => {
    vi.useRealTimers()
    resetSessionFreshness()
  })

  it('proactively rotates cookies before the access token expires', async () => {
    let refreshCount = 0
    server.use(
      mswHttp.post(`${API}/refresh`, () => {
        refreshCount += 1
        return new HttpResponse(null, { status: 200 })
      }),
    )

    vi.useFakeTimers()
    markSessionFresh()
    const stop = startBackgroundSessionRefresh(() => true, {
      checkIntervalMs: 1000,
      refreshAfterMs: 5000,
      retryAfterMs: 1000,
    })

    await vi.advanceTimersByTimeAsync(4500)
    expect(refreshCount).toBe(0)

    await vi.advanceTimersByTimeAsync(1000)
    expect(refreshCount).toBe(1)

    await vi.advanceTimersByTimeAsync(5000)
    expect(refreshCount).toBe(2)
    stop()
  })

  it('does not refresh for anonymous visitors', async () => {
    let refreshCount = 0
    server.use(
      mswHttp.post(`${API}/refresh`, () => {
        refreshCount += 1
        return HttpResponse.json({ detail: 'anonymous' }, { status: 401 })
      }),
    )

    vi.useFakeTimers()
    const stop = startBackgroundSessionRefresh(() => false, {
      checkIntervalMs: 1000,
      refreshAfterMs: 5000,
    })

    await vi.advanceTimersByTimeAsync(20_000)
    expect(refreshCount).toBe(0)
    stop()
  })
})
