import { describe, expect, it } from 'vitest'

import {
  ALLOWED_AVATAR_TYPES,
  MAX_AVATAR_SIZE_BYTES,
  validateAvatarFile,
} from '@/features/profile/utils/avatar'

describe('validateAvatarFile', () => {
  it.each(ALLOWED_AVATAR_TYPES)('accepts supported type %s', (type) => {
    expect(validateAvatarFile({ size: 1024, type })).toBeNull()
  })

  it('rejects empty files', () => {
    expect(validateAvatarFile({ size: 0, type: 'image/png' })).toContain('пустой')
  })

  it('rejects files larger than 5 MB', () => {
    expect(validateAvatarFile({ size: MAX_AVATAR_SIZE_BYTES + 1, type: 'image/png' })).toContain(
      'больше 5 МБ',
    )
  })

  it('rejects unsupported content types', () => {
    expect(validateAvatarFile({ size: 1024, type: 'image/gif' })).toContain('JPEG, PNG и WebP')
    expect(validateAvatarFile({ size: 1024, type: 'text/plain' })).toContain('JPEG, PNG и WebP')
  })
})
