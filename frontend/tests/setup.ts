import { vi } from 'vitest'

// В jsdom относительный baseURL у bare axios (refresh) не разрешается,
// поэтому в тестах API живёт на абсолютном локальном адресе.
import.meta.env.VITE_API_BASE_URL = 'http://localhost/api/v1'

if (typeof window !== 'undefined') {
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: vi.fn().mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })),
  })
}
