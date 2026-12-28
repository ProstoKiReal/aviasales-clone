import { describe, expect, it } from 'vitest'

import { isStrongPassword, PASSWORD_RULES, passwordFieldSchema } from '@/shared/utils/password'

describe('password rules', () => {
  it('requires every rule from the backend policy', () => {
    const labels = PASSWORD_RULES.map((rule) => rule.id)
    expect(labels).toEqual(['length', 'upper', 'digit', 'special'])
  })

  it.each([
    ['Travel2026!', true],
    ['travel2026!', false],
    ['Travel2026', false],
    ['Travel!', false],
    ['', false],
  ])('validates %s', (password, expected) => {
    expect(isStrongPassword(password)).toBe(expected)
  })

  it('exposes a readable zod error', () => {
    const result = passwordFieldSchema.safeParse('weak')
    expect(result.success).toBe(false)
    if (!result.success) {
      expect(result.error.issues[0]?.message).toBe('Пароль не соответствует требованиям')
    }
  })
})
