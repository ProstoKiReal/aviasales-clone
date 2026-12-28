import axios from 'axios'

interface ApiErrorOptions {
  status?: number
  code?: string
  detail?: string
  retryAfterSeconds?: number
  cause?: unknown
}

const STATUS_MESSAGES: Record<number, string> = {
  400: 'Некорректный запрос. Проверьте введённые данные.',
  401: 'Требуется вход в аккаунт.',
  403: 'Недостаточно прав для этого действия.',
  404: 'Данные не найдены.',
  409: 'Эти данные уже используются.',
  422: 'Операция недоступна в текущем состоянии.',
  429: 'Слишком много попыток. Попробуйте немного позже.',
  500: 'Сервер временно недоступен. Попробуйте позже.',
  502: 'Сервис временно недоступен. Попробуйте позже.',
  503: 'Сервис временно недоступен. Попробуйте позже.',
  504: 'Сервис не ответил вовремя. Попробуйте позже.',
}

export class ApiError extends Error {
  readonly status?: number
  readonly code?: string
  readonly detail?: string
  readonly retryAfterSeconds?: number

  constructor(message: string, options: ApiErrorOptions = {}) {
    super(message, { cause: options.cause })
    this.name = 'ApiError'
    this.status = options.status
    this.code = options.code
    this.detail = options.detail
    this.retryAfterSeconds = options.retryAfterSeconds
  }
}

function readRetryAfter(value: unknown): number | undefined {
  if (typeof value !== 'string' && typeof value !== 'number') return undefined
  const seconds = Number(value)
  if (Number.isFinite(seconds) && seconds >= 0) return Math.ceil(seconds)

  const date = Date.parse(String(value))
  if (Number.isNaN(date)) return undefined
  return Math.max(0, Math.ceil((date - Date.now()) / 1000))
}

function readDetail(data: unknown): string | undefined {
  if (!data || typeof data !== 'object') return undefined
  const record = data as Record<string, unknown>

  if (typeof record.detail === 'string') return record.detail
  if (Array.isArray(record.detail)) {
    const first = record.detail[0]
    if (
      first &&
      typeof first === 'object' &&
      typeof (first as { msg?: unknown }).msg === 'string'
    ) {
      return (first as { msg: string }).msg
    }
  }

  const nested = record.error
  if (nested && typeof nested === 'object') {
    const message = (nested as { message?: unknown }).message
    if (typeof message === 'string') return message
  }

  return undefined
}

function readCode(data: unknown): string | undefined {
  if (!data || typeof data !== 'object') return undefined
  const record = data as Record<string, unknown>
  const nested = record.error
  if (nested && typeof nested === 'object') {
    const code = (nested as { code?: unknown }).code
    if (typeof code === 'string') return code
  }
  return typeof record.code === 'string' ? record.code : undefined
}

export function normalizeApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error

  if (axios.isAxiosError(error)) {
    const response = error.response
    if (!response) {
      const isTimeout = error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT'
      return new ApiError(
        isTimeout
          ? 'Сервер не ответил вовремя. Попробуйте ещё раз.'
          : 'Не удалось связаться с сервером. Проверьте подключение и попробуйте снова.',
        { code: error.code, cause: error },
      )
    }

    const status = response.status
    const data: unknown = response.data
    const code = readCode(data)
    const detail = readDetail(data)

    return new ApiError(STATUS_MESSAGES[status] ?? 'Что-то пошло не так. Попробуйте ещё раз.', {
      status,
      code,
      detail,
      retryAfterSeconds: readRetryAfter(response.headers?.['retry-after']),
      cause: error,
    })
  }

  if (error instanceof Error) {
    return new ApiError(error.message || 'Неизвестная ошибка.', { cause: error })
  }

  return new ApiError('Неизвестная ошибка.')
}

export function getErrorMessage(error: unknown, fallback?: string): string {
  const normalized = normalizeApiError(error)
  return normalized.status === 429 || !fallback ? normalized.message : fallback
}
