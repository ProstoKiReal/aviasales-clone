<script setup lang="ts">
import AppLogo from '@/shared/ui/AppLogo.vue'
import ThemeToggle from '@/shared/ui/ThemeToggle.vue'
</script>

<template>
  <div class="grid min-h-screen bg-default lg:grid-cols-[1.05fr_minmax(0,1fr)]">
    <aside
      class="auth-stage relative hidden overflow-hidden p-10 text-white lg:flex lg:flex-col lg:justify-between xl:p-14"
    >
      <div class="route-dots absolute inset-0 opacity-45" aria-hidden="true" />
      <svg
        class="pointer-events-none absolute -right-28 top-16 h-[34rem] w-[34rem] opacity-70"
        viewBox="0 0 520 520"
        fill="none"
        aria-hidden="true"
      >
        <circle cx="300" cy="250" r="195" stroke="rgba(255,255,255,0.12)" stroke-width="1.5" />
        <circle
          cx="300"
          cy="250"
          r="135"
          stroke="rgba(255,255,255,0.1)"
          stroke-width="1.5"
          stroke-dasharray="4 10"
        />
        <path
          d="M-20 410C110 360 130 190 255 182c98-7 137 99 295 26"
          stroke="rgba(147,197,253,0.65)"
          stroke-width="2"
          stroke-dasharray="3 11"
          stroke-linecap="round"
        />
        <circle cx="255" cy="182" r="7" fill="#fbbf24" />
        <circle cx="255" cy="182" r="15" stroke="rgba(251,191,36,0.45)" stroke-width="2" />
      </svg>

      <div class="relative z-10">
        <AppLogo tone="light" />
      </div>

      <div class="relative z-10 my-10 max-w-lg">
        <span
          class="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3.5 py-1.5 text-xs font-semibold text-blue-100 backdrop-blur-sm"
        >
          <UIcon name="i-lucide-sparkles" class="size-3.5 text-sun-300" />
          Пространство путешественника
        </span>
        <h1 class="mt-5 text-4xl font-extrabold leading-[1.08] tracking-[-0.045em] xl:text-5xl">
          Дорога начинается<br />
          с простого входа.
        </h1>
        <p class="mt-5 max-w-md text-base leading-7 text-blue-100/80">
          Управляйте профилем, защитой аккаунта и уведомлениями — чтобы быть на связи перед каждым
          перелётом.
        </p>
      </div>

      <div class="relative z-10 max-w-md">
        <div
          class="ticket-cutout rounded-2xl bg-white p-5 text-slate-900 shadow-[0_30px_80px_-30px_rgba(0,0,0,0.7)]"
        >
          <div class="flex items-start justify-between gap-4">
            <div>
              <p class="text-[0.65rem] font-bold uppercase tracking-[0.16em] text-slate-500">
                Посадочный талон
              </p>
              <p class="mt-1.5 text-lg font-extrabold tracking-[-0.03em]">
                Москва → Санкт-Петербург
              </p>
            </div>
            <span
              class="grid size-9 shrink-0 place-items-center rounded-xl bg-brand-600 text-white"
            >
              <UIcon name="i-lucide-plane" class="size-4.5" />
            </span>
          </div>
          <div class="ticket-divider my-4" />
          <div class="flex items-center justify-between gap-4 text-xs">
            <div>
              <p class="font-semibold uppercase tracking-wider text-slate-400">Рейс</p>
              <p class="mt-1 text-sm font-bold">AT 204</p>
            </div>
            <div>
              <p class="font-semibold uppercase tracking-wider text-slate-400">Выход</p>
              <p class="mt-1 text-sm font-bold">B12</p>
            </div>
            <div class="ml-auto flex h-8 items-end gap-[3px]" aria-hidden="true">
              <span
                v-for="(height, index) in [10, 22, 14, 26, 18, 9, 24, 15, 28, 12, 20, 16, 25, 11]"
                :key="index"
                class="w-1 rounded-full bg-slate-800"
                :style="{ height: `${height}px` }"
              />
            </div>
          </div>
        </div>
      </div>
    </aside>

    <main class="flex min-h-screen flex-col bg-default">
      <div class="flex items-center justify-between p-4 lg:hidden">
        <AppLogo />
        <ThemeToggle />
      </div>

      <div class="relative flex flex-1 items-center justify-center px-4 py-8 sm:px-8 sm:py-12">
        <div class="absolute right-4 top-4 hidden lg:block">
          <ThemeToggle />
        </div>
        <div class="w-full max-w-md">
          <RouterView v-slot="{ Component, route }">
            <Transition name="page" mode="out-in">
              <component :is="Component" :key="route.path" />
            </Transition>
          </RouterView>
        </div>
      </div>

      <footer class="px-4 pb-5 text-center text-xs text-muted">
        © {{ new Date().getFullYear() }} AeroTrip · Учебный проект
      </footer>
    </main>
  </div>
</template>
