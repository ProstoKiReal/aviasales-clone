import { z } from 'zod'

export interface PasswordRule {
  id: string
  label: string
  test: (value: string) => boolean
}

export const PASSWORD_RULES: PasswordRule[] = [
  { id: 'length', label: 'Не менее 8 символов', test: (value) => value.length >= 8 },
  { id: 'upper', label: 'Заглавная латинская буква', test: (value) => /[A-Z]/.test(value) },
  { id: 'digit', label: 'Хотя бы одна цифра', test: (value) => /[0-9]/.test(value) },
  {
    id: 'special',
    label: 'Спецсимвол: ! @ # $ % ^ & * ( ) , . ? : " { } | < >',
    test: (value) => /[!@#$%^&*(),.?":{}|<>]/.test(value),
  },
]

export function isStrongPassword(value: string): boolean {
  return PASSWORD_RULES.every((rule) => rule.test(value))
}

export const passwordFieldSchema = z
  .string()
  .min(1, 'Введите пароль')
  .max(255, 'Пароль слишком длинный')
  .refine(isStrongPassword, 'Пароль не соответствует требованиям')
