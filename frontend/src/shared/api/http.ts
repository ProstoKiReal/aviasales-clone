import axios, { type AxiosRequestConfig, type InternalAxiosRequestConfig } from 'axios'

import { env } from '@/shared/config/env'
import { normalizeApiError } from './errors'

type RetriableRequestConfig = InternalAxiosRequestConfig & { _retry?: boolean }

const NO_REFRESH_SUFFIXES = [
  '/users/register',
  '/users/verify-email',
  '/users/login',
  '/users/check-code',
  '/users/resend-otp',
  '/users/refresh',
]

let refreshPromise: Promise<boolean> | null = null
let expiryNotifiedFor: Promise<boolean> | null = null
let sessionExpiredHandler: (() => void) | null = null
let lastSuccessfulRefreshAt = 0
let lastRefreshAttemptAt = 0

export const http = axios.create({
  baseURL: env.apiBaseUrl,
  withCredentials: true,
  timeout: 20_000,
  headers: {
    Accept: 'application/json',
  },
})

export function setSessionExpiredHandler(handler: (() => void) | null): void {
  sessionExpiredHandler = handler
}

function shouldSkipRefresh(url: string | undefined): boolean {
  if (!url) return true
  const path = url.split('?')[0] ?? url
  return NO_REFRESH_SUFFIXES.some((suffix) => path.endsWith(suffix))
}

export function markSessionFresh(): void {
  lastSuccessfulRefreshAt = Date.now()
  lastRefreshAttemptAt = 0
}

export function resetSessionFreshness(): void {
  lastSuccessfulRefreshAt = 0
  lastRefreshAttemptAt = 0
}

async function performRefresh(): Promise<boolean> {
  lastRefreshAttemptAt = Date.now()
  try {
    // Отдельный axios без интерцепторов: иначе ошибка refresh запустит новый refresh.
    await axios.post(`${env.apiBaseUrl}/user-service/users/refresh`, null, {
      withCredentials: true,
      timeout: 15_000,
      headers: { Accept: 'application/json' },
    })
    lastSuccessfulRefreshAt = Date.now()
    lastRefreshAttemptAt = 0
    return true
  } catch {
    return false
  }
}

async function refreshWithCrossTabLock(): Promise<boolean> {
  if (typeof navigator !== 'undefined' && navigator.locks?.request) {
    return navigator.locks.request('aerotrip-auth-refresh', performRefresh)
  }
  return performRefresh()
}

export function refreshSession(): Promise<boolean> {
  if (!refreshPromise) {
    refreshPromise = refreshWithCrossTabLock().finally(() => {
      refreshPromise = null
    })
  }
  return refreshPromise
}

export interface BackgroundRefreshOptions {
  /** Как часто проверять, не пора ли обновить сессию. */
  checkIntervalMs?: number
  /** Через сколько после последнего refresh обновлять access token заранее. */
  refreshAfterMs?: number
  /** Минимальная пауза между неудачными попытками. */
  retryAfterMs?: number
}

/**
 * Фоновое продление сессии, пока приложение открыто.
 *
 * Access token живёт 15 минут. За 5 минут до истечения (по умолчанию через
 * 10 минут после последнего refresh) браузер заранее меняет пару access+refresh.
 * При 401 на обычный запрос всё равно срабатывает реактивный refresh в интерцепторе.
 */
export function startBackgroundSessionRefresh(
  isAuthenticated: () => boolean,
  options: BackgroundRefreshOptions = {},
): () => void {
  const checkIntervalMs = options.checkIntervalMs ?? 60_000
  const refreshAfterMs = options.refreshAfterMs ?? 10 * 60_000
  const retryAfterMs = options.retryAfterMs ?? 30_000

  const maybeRefresh = (): void => {
    if (!isAuthenticated() || document.visibilityState === 'hidden') return

    const now = Date.now()
    if (lastSuccessfulRefreshAt > 0 && now - lastSuccessfulRefreshAt < refreshAfterMs) return
    if (lastRefreshAttemptAt > 0 && now - lastRefreshAttemptAt < retryAfterMs) return

    void refreshSession()
  }

  const onVisibilityChange = (): void => {
    if (document.visibilityState === 'visible') maybeRefresh()
  }

  const timer = window.setInterval(maybeRefresh, checkIntervalMs)
  document.addEventListener('visibilitychange', onVisibilityChange)
  window.addEventListener('focus', maybeRefresh)

  return () => {
    window.clearInterval(timer)
    document.removeEventListener('visibilitychange', onVisibilityChange)
    window.removeEventListener('focus', maybeRefresh)
  }
}

function notifySessionExpired(requestRefresh: Promise<boolean>): void {
  if (expiryNotifiedFor === requestRefresh) return
  expiryNotifiedFor = requestRefresh
  sessionExpiredHandler?.()
}

http.interceptors.response.use(
  (response) => response,
  async (error: unknown) => {
    if (!axios.isAxiosError(error)) return Promise.reject(normalizeApiError(error))

    const config = error.config as RetriableRequestConfig | undefined
    const status = error.response?.status

    if (status !== 401 || !config || config._retry || shouldSkipRefresh(config.url)) {
      return Promise.reject(normalizeApiError(error))
    }

    config._retry = true
    const pendingRefresh = refreshSession()
    const refreshed = await pendingRefresh

    if (refreshed) {
      return http.request(config as AxiosRequestConfig)
    }

    notifySessionExpired(pendingRefresh)
    return Promise.reject(normalizeApiError(error))
  },
)
