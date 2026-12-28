import { defineStore } from 'pinia'

import { getMe } from '@/entities/user/api'
import type { User } from '@/entities/user/types'
import { normalizeApiError } from '@/shared/api/errors'
import { markSessionFresh, resetSessionFreshness } from '@/shared/api/http'
import { queryClient } from '@/shared/api/query-client'
import { broadcastAuth } from '@/shared/utils/auth-broadcast'
import { checkOtpCode, logout as logoutRequest } from '../api/auth-api'

interface SessionState {
  user: User | null
  initialized: boolean
}

export const useSessionStore = defineStore('session', {
  state: (): SessionState => ({
    user: null,
    initialized: false,
  }),

  getters: {
    isAuthenticated: (state): boolean => state.user !== null,
    isAdmin: (state): boolean => state.user?.role === 'admin',
  },

  actions: {
    async bootstrap(): Promise<void> {
      if (this.initialized) return
      try {
        this.user = await getMe()
        markSessionFresh()
      } catch {
        this.user = null
      } finally {
        this.initialized = true
      }
    },

    async refreshUser(): Promise<boolean> {
      try {
        this.user = await getMe()
        this.initialized = true
        return true
      } catch {
        return false
      }
    },

    setUser(user: User): void {
      this.user = user
      this.initialized = true
    },

    clearSession(): void {
      this.user = null
      this.initialized = true
      resetSessionFreshness()
      queryClient.clear()
      sessionStorage.removeItem('aerotrip:verify-email-notice-shown')
      sessionStorage.removeItem('aerotrip:verify-email-resend-at')
    },

    handleSessionExpired(): void {
      this.clearSession()
      broadcastAuth('logout')
    },

    async completeOtp(otpCode: string): Promise<void> {
      await checkOtpCode(otpCode)
      this.user = await getMe()
      this.initialized = true
      markSessionFresh()
      sessionStorage.removeItem('aerotrip:verify-email-notice-shown')
      sessionStorage.removeItem('aerotrip:verify-email-resend-at')
      broadcastAuth('login')
    },

    async logout(): Promise<void> {
      try {
        await logoutRequest()
      } catch (error) {
        const normalized = normalizeApiError(error)
        if (normalized.status === 401) {
          this.handleSessionExpired()
          return
        }
        throw normalized
      }

      this.clearSession()
      broadcastAuth('logout')
    },
  },
})
