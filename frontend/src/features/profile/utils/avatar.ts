export const MAX_AVATAR_SIZE_BYTES = 5 * 1024 * 1024
export const ALLOWED_AVATAR_TYPES = ['image/jpeg', 'image/png', 'image/webp'] as const

type AvatarFileLike = Pick<File, 'size' | 'type'>

export function validateAvatarFile(file: AvatarFileLike): string | null {
  if (file.size <= 0) return 'Файл пустой. Выберите другое изображение.'
  if (file.size > MAX_AVATAR_SIZE_BYTES) return 'Файл больше 5 МБ. Выберите изображение меньше.'
  if (!ALLOWED_AVATAR_TYPES.includes(file.type as (typeof ALLOWED_AVATAR_TYPES)[number])) {
    return 'Поддерживаются только изображения JPEG, PNG и WebP.'
  }
  return null
}
