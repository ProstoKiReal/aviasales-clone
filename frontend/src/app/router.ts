import { defineComponent } from 'vue'
import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

import { useSessionStore } from '@/features/auth/model/session'
import { getSafeRedirect } from '@/shared/utils/navigation'

const BlankPage = defineComponent({
  name: 'BlankPage',
  render: () => null,
})

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'home',
    component: BlankPage,
    meta: { title: 'Главная' },
  },
  {
    path: '/',
    component: () => import('@/app/layouts/AuthLayout.vue'),
    children: [
      {
        path: 'login',
        name: 'login',
        component: () => import('@/pages/auth/LoginPage.vue'),
        meta: { guestOnly: true, title: 'Вход' },
      },
      {
        path: 'login/otp',
        name: 'otp',
        component: () => import('@/pages/auth/OtpPage.vue'),
        meta: { guestOnly: true, title: 'Подтверждение входа' },
      },
      {
        path: 'register',
        name: 'register',
        component: () => import('@/pages/auth/RegisterPage.vue'),
        meta: { guestOnly: true, title: 'Регистрация' },
      },
      {
        path: 'verify-email',
        name: 'verify-email',
        component: () => import('@/pages/auth/VerifyEmailPage.vue'),
        meta: { title: 'Подтверждение почты' },
      },
    ],
  },
  {
    path: '/',
    component: () => import('@/app/layouts/AppLayout.vue'),
    children: [
      {
        path: 'forbidden',
        name: 'forbidden',
        component: () => import('@/pages/ForbiddenPage.vue'),
        meta: { requiresAuth: true, title: 'Доступ ограничен' },
      },
      {
        path: 'account',
        component: () => import('@/app/layouts/AccountLayout.vue'),
        meta: { requiresAuth: true },
        children: [
          {
            path: '',
            name: 'account',
            component: () => import('@/pages/account/AccountOverviewPage.vue'),
            meta: { title: 'Личный кабинет' },
          },
          {
            path: 'profile',
            name: 'profile',
            component: () => import('@/pages/account/ProfilePage.vue'),
            meta: { title: 'Профиль' },
          },
          {
            path: 'security',
            name: 'security',
            component: () => import('@/pages/account/SecurityPage.vue'),
            meta: { title: 'Безопасность' },
          },
          {
            path: 'notifications',
            name: 'notification-settings',
            component: () => import('@/pages/account/NotificationSettingsPage.vue'),
            meta: { title: 'Уведомления' },
          },
          {
            path: 'notifications/history',
            name: 'notification-history',
            component: () => import('@/pages/account/NotificationHistoryPage.vue'),
            meta: { title: 'История уведомлений' },
          },
        ],
      },
      {
        path: 'admin/users',
        name: 'admin-users',
        component: () => import('@/pages/admin/AdminUsersPage.vue'),
        meta: { requiresAuth: true, roles: ['admin'], title: 'Пользователи' },
      },
      {
        path: 'admin/users/:id',
        name: 'admin-user-details',
        component: () => import('@/pages/admin/AdminUserDetailsPage.vue'),
        meta: { requiresAuth: true, roles: ['admin'], title: 'Карточка пользователя' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/app/layouts/StandaloneLayout.vue'),
    children: [
      {
        path: '',
        name: 'not-found-page',
        component: () => import('@/pages/NotFoundPage.vue'),
        meta: { title: 'Страница не найдена' },
      },
    ],
  },
]

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, behavior: 'smooth' }
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  const session = useSessionStore()
  if (!session.initialized) await session.bootstrap()

  if (to.name === 'home') {
    return session.isAuthenticated ? { name: 'account' } : { name: 'login' }
  }

  if (to.meta.requiresAuth && !session.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  if (to.meta.guestOnly && session.isAuthenticated) {
    return getSafeRedirect(to.query.redirect)
  }

  const allowedRoles = to.meta.roles
  if (allowedRoles?.length && (!session.user || !allowedRoles.includes(session.user.role))) {
    return { name: 'forbidden' }
  }

  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} — AeroTrip` : 'AeroTrip'
})
