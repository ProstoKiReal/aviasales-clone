/**
 * Разрешает только внутренние абсолютные пути. Защищает от open redirect
 * через ?redirect=//evil.example и похожие варианты.
 */
export function getSafeRedirect(value: unknown, fallback = '/account'): string {
  if (typeof value !== 'string') return fallback
  const candidate = value.trim()
  if (!candidate.startsWith('/') || candidate.startsWith('//') || candidate.includes('\\')) {
    return fallback
  }
  return candidate
}
