import { describe, expect, it } from 'vitest'

import { getSafeRedirect } from '@/shared/utils/navigation'

describe('getSafeRedirect', () => {
  it.each(['/account', '/account/notifications', '/admin/users?page=1'])(
    'keeps internal path %s',
    (path) => {
      expect(getSafeRedirect(path)).toBe(path)
    },
  )

  it.each([
    'https://evil.example',
    '//evil.example/account',
    '/\\evil.example',
    'javascript:alert(1)',
    '',
    null,
    undefined,
  ])('rejects unsafe value %s', (value) => {
    expect(getSafeRedirect(value)).toBe('/account')
  })

  it('uses a custom fallback', () => {
    expect(getSafeRedirect('//evil.example', '/login')).toBe('/login')
  })
})
