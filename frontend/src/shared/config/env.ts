function normalizeBaseUrl(value: string | undefined): string {
  const baseUrl = value?.trim() || '/api/v1'
  return baseUrl.endsWith('/') ? baseUrl.slice(0, -1) : baseUrl
}

export const env = {
  apiBaseUrl: normalizeBaseUrl(import.meta.env.VITE_API_BASE_URL),
} as const
