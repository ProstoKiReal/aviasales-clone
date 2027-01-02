import { z } from 'zod'

import { passwordFieldSchema } from '@/shared/utils/password'

const EMAIL_PATTERN = /^\S+@\S+\.\S+$/

export const emailSchema = z
  .string()
  .trim()
  .min(1, 'Введите email')
  .max(255, 'Email слишком длинный')
  .regex(EMAIL_PATTERN, 'Введите корректный email')

export const loginSchema = z.object({
  email: emailSchema,
  password: z.string().min(1, 'Введите пароль').max(255, 'Слишком длинный пароль'),
})

export const registerSchema = z
  .object({
    username: z.string().trim().min(1, 'Введите имя пользователя').max(30, 'Не более 30 символов'),
    email: emailSchema,
    password: passwordFieldSchema,
    confirmPassword: z.string().min(1, 'Повторите пароль'),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Пароли не совпадают',
    path: ['confirmPassword'],
  })

export const otpSchema = z.object({
  otp_code: z.string().regex(/^\d{6}$/, 'Введите шестизначный код из письма или Telegram'),
})

export const newPasswordSchema = z
  .object({
    password: passwordFieldSchema,
    confirmPassword: z.string().min(1, 'Повторите пароль'),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Пароли не совпадают',
    path: ['confirmPassword'],
  })

export const profileSchema = z.object({
  username: z.string().trim().min(1, 'Введите имя пользователя').max(30, 'Не более 30 символов'),
  bio: z.string().trim().max(500, 'Не более 500 символов'),
  location: z.string().trim().max(100, 'Не более 100 символов'),
})

export type LoginFormValues = z.infer<typeof loginSchema>
export type RegisterFormValues = z.infer<typeof registerSchema>
export type OtpFormValues = z.infer<typeof otpSchema>
export type ProfileFormValues = z.infer<typeof profileSchema>
export type NewPasswordFormValues = z.infer<typeof newPasswordSchema>
