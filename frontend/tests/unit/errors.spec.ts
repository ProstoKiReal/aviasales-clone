import type { AxiosResponse } from 'axios'
import { describe, expect, it } from 'vitest'

import { ApiError, normalizeApiError } from '@/shared/api/errors'
import {
  getLoginErrorMessage,
  getOtpErrorMessage,
  getRegisterErrorMessage,
  getVerifyEmailErrorMessage,
} from '@/features/auth/utils/auth-messages'

function axiosErrorWithResponse(
  status: number,
  data: unknown,
  headers: Record<string, string> = {},
): unknown {
  return {
    isAxiosError: true,
    response: {
      status,
      data,
      headers,
      statusText: '',
      config: {},
    } satisfies Partial<AxiosResponse>,
  }
}

describe('normalizeApiError', () => {
  it('keeps an existing ApiError', () => {
    const error = new ApiError('ready', { status: 401 })
    expect(normalizeApiError(error)).toBe(error)
  })

  it('maps network failures', () => {
    const error = normalizeApiError({ isAxiosError: true, code: 'ERR_NETWORK' })
    expect(error.status).toBeUndefined()
    expect(error.message).toContain('Не удалось связаться с сервером')
  })

  it('maps timeout failures', () => {
    const error = normalizeApiError({ isAxiosError: true, code: 'ECONNABORTED' })
    expect(error.message).toContain('не ответил вовремя')
  })

  it('reads Go-style notification errors', () => {
    const error = normalizeApiError(
      axiosErrorWithResponse(422, {
        error: { code: 'telegram_not_linked', message: 'telegram is not linked' },
      }),
    )
    expect(error.status).toBe(422)
    expect(error.code).toBe('telegram_not_linked')
    expect(error.detail).toBe('telegram is not linked')
  })

  it('reads FastAPI string and validation details', () => {
    expect(
      normalizeApiError(axiosErrorWithResponse(409, { detail: 'already exists' })).detail,
    ).toBe('already exists')
    expect(
      normalizeApiError(axiosErrorWithResponse(422, { detail: [{ msg: 'bad field' }] })).detail,
    ).toBe('bad field')
  })

  it('reads Retry-After for rate limits', () => {
    const error = normalizeApiError(
      axiosErrorWithResponse(429, { detail: 'rate limit' }, { 'retry-after': '42' }),
    )
    expect(error.retryAfterSeconds).toBe(42)
    expect(error.message).toContain('Слишком много попыток')
  })
})

describe('auth error messages', () => {
  it('localizes login, registration and verification errors', () => {
    expect(getLoginErrorMessage(axiosErrorWithResponse(401, {}))).toBe('Неверный email или пароль.')
    expect(getRegisterErrorMessage(axiosErrorWithResponse(409, {}))).toContain(
      'уже зарегистрирован',
    )
    expect(getRegisterErrorMessage(axiosErrorWithResponse(400, {}))).toContain(
      'не соответствует требованиям',
    )
    expect(getVerifyEmailErrorMessage(axiosErrorWithResponse(400, {}))).toContain('Срок действия')
    expect(getVerifyEmailErrorMessage(axiosErrorWithResponse(404, {}))).toContain(
      'уже использована',
    )
  })

  it('explains invalid and expired OTP', () => {
    expect(getOtpErrorMessage(axiosErrorWithResponse(403, {}))).toContain('Неверный код')
    expect(getOtpErrorMessage(axiosErrorWithResponse(401, {}))).toContain('истекло')
  })
})
