import { describe, expect, it } from 'vitest'

import { formatCountdown, formatDateTime, getInitials, pluralizeRu } from '@/shared/utils/format'

describe('format helpers', () => {
  it('formats countdown safely', () => {
    expect(formatCountdown(65)).toBe('01:05')
    expect(formatCountdown(-10)).toBe('00:00')
    expect(formatCountdown(0.2)).toBe('00:01')
  })

  it('builds initials for one and two words', () => {
    expect(getInitials('Анна')).toBe('АН')
    expect(getInitials('Анна Мария')).toBe('АМ')
    expect(getInitials('  ')).toBe('?')
  })

  it('returns a dash for invalid dates', () => {
    expect(formatDateTime('not-a-date')).toBe('—')
    expect(formatDateTime('2026-01-15T10:30:00Z')).not.toBe('—')
  })

  it('declines plural forms in Russian', () => {
    const forms: [string, string, string] = ['письмо', 'письма', 'писем']
    expect(pluralizeRu(1, forms)).toBe('письмо')
    expect(pluralizeRu(2, forms)).toBe('письма')
    expect(pluralizeRu(5, forms)).toBe('писем')
    expect(pluralizeRu(11, forms)).toBe('писем')
    expect(pluralizeRu(21, forms)).toBe('письмо')
  })
})
