import type { User } from '@/entities/user/types'
import { http } from '@/shared/api/http'

export interface RegisterPayload {
  username: string
  email: string
  password: string
}

export interface LoginPayload {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
}

const BASE_PATH = '/user-service/users'

export async function register(payload: RegisterPayload): Promise<User> {
  const { data } = await http.post<User>(`${BASE_PATH}/register`, payload)
  return data
}

export async function verifyEmail(token: string): Promise<boolean> {
  const { data } = await http.post<boolean>(`${BASE_PATH}/verify-email`, { token })
  return data
}

export async function login(payload: LoginPayload): Promise<LoginResponse> {
  const { data } = await http.post<LoginResponse>(`${BASE_PATH}/login`, payload)
  return data
}

export async function checkOtpCode(otpCode: string): Promise<void> {
  await http.post(`${BASE_PATH}/check-code`, { otp_code: otpCode })
}

export async function resendOtp(): Promise<void> {
  await http.post(`${BASE_PATH}/resend-otp`)
}

export async function resendVerificationEmail(): Promise<void> {
  await http.post(`${BASE_PATH}/resend-verification`)
}

export async function logout(): Promise<void> {
  await http.post(`${BASE_PATH}/logout`)
}
