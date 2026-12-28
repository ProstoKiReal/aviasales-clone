import { normalizeApiError } from '@/shared/api/errors'

export function getLoginErrorMessage(error: unknown): string {
  const normalized = normalizeApiError(error)
  if (normalized.status === 401) return 'Неверный email или пароль.'
  if (normalized.status === 429) return normalized.message
  return normalized.message
}

export function getRegisterErrorMessage(error: unknown): string {
  const normalized = normalizeApiError(error)
  if (normalized.status === 409) return 'Пользователь с таким email уже зарегистрирован.'
  if (normalized.status === 400) return 'Пароль не соответствует требованиям.'
  return normalized.message
}

export function getOtpErrorMessage(error: unknown): string {
  const normalized = normalizeApiError(error)
  if (normalized.status === 403) return 'Неверный код. Проверьте цифры и попробуйте снова.'
  if (normalized.status === 401) {
    return 'Время на ввод кода истекло. Войдите снова, чтобы получить новый код.'
  }
  return normalized.message
}

export function getResendVerificationErrorMessage(error: unknown): string {
  const normalized = normalizeApiError(error)
  if (normalized.status === 409) return 'Почта уже подтверждена.'
  if (normalized.status === 429) {
    return 'Слишком часто. Попробуйте отправить письмо немного позже.'
  }
  if (normalized.status === 401) {
    return 'Сессия истекла. Войдите снова, чтобы отправить письмо.'
  }
  return normalized.message
}

export function getVerifyEmailErrorMessage(error: unknown): string {
  const normalized = normalizeApiError(error)
  if (normalized.status === 400) {
    return 'Срок действия ссылки истёк. Ссылка действует ограниченное время.'
  }
  if (normalized.status === 404) {
    return 'Ссылка уже использована или токен недействителен.'
  }
  return normalized.message
}
