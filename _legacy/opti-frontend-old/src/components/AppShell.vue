<template>
  <div class="min-h-screen px-3 py-3 text-slate-900 dark:text-slate-100 sm:px-4 sm:py-4">
    <div class="mx-auto grid min-h-[calc(100vh-1.5rem)] max-w-[1440px] grid-cols-1 gap-3 lg:grid-cols-[260px_minmax(0,1fr)]">
      <aside class="rounded-[32px] bg-white/72 p-4 shadow-[0_20px_70px_rgba(15,23,42,0.10)] ring-1 ring-black/5 backdrop-blur-2xl dark:bg-slate-900/82 dark:ring-white/10 lg:p-5">
        <div class="flex items-center gap-4 rounded-[24px] px-2 py-3">
          <div class="flex h-12 w-12 items-center justify-center rounded-[20px] bg-slate-900 text-sm font-semibold text-white shadow-sm dark:bg-white dark:text-slate-900">
            O
          </div>
          <div>
            <div class="text-sm font-semibold tracking-tight text-slate-950 dark:text-white">Opti</div>
            <div class="text-xs text-slate-500 dark:text-slate-400">Personal OS</div>
          </div>
        </div>

        <nav class="mt-6 space-y-1.5">
          <router-link
            v-for="item in items"
            :key="item.to"
            :to="item.to"
            class="flex items-center justify-between rounded-[20px] px-4 py-3 text-sm font-medium transition-all duration-150"
            :class="route.path === item.to
              ? 'bg-slate-900 text-white shadow-sm dark:bg-white dark:text-slate-900'
              : 'text-slate-600 hover:bg-white/70 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/80 dark:hover:text-white'"
          >
            <span>{{ item.label }}</span>
            <span v-if="route.path === item.to" class="h-2 w-2 rounded-full bg-white/80 dark:bg-slate-900"></span>
          </router-link>
        </nav>

        <div class="mt-8 rounded-[24px] bg-slate-50/85 px-4 py-4 ring-1 ring-black/5 dark:bg-slate-950/60 dark:ring-white/10">
          <div class="text-xs font-semibold uppercase tracking-[0.18em] text-slate-400 dark:text-slate-500">Workspace</div>
          <p class="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-400">
            Quiet, local-first productivity surface for tasks, planning, and review.
          </p>
        </div>
      </aside>

      <section class="rounded-[36px] bg-white/80 shadow-[0_24px_90px_rgba(15,23,42,0.12)] ring-1 ring-black/5 backdrop-blur-2xl dark:bg-slate-900/88 dark:ring-white/10">
        <div class="border-b border-slate-200/70 px-6 py-6 dark:border-slate-800/80 sm:px-8 lg:px-10">
          <div class="flex flex-col gap-5 xl:flex-row xl:items-end xl:justify-between">
            <div>
              <p class="mb-3 text-[11px] font-semibold uppercase tracking-[0.22em] text-slate-400 dark:text-slate-500">Personal productivity</p>
              <h1 class="text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl dark:text-white">{{ title }}</h1>
              <p v-if="subtitle" class="mt-3 max-w-2xl text-sm leading-7 text-slate-600 dark:text-slate-400">
                {{ subtitle }}
              </p>
            </div>
            <div v-if="$slots.actions" class="flex items-center gap-3">
              <slot name="actions" />
            </div>
          </div>
        </div>

        <main class="px-6 py-6 sm:px-8 lg:px-10 lg:py-8">
          <slot />
        </main>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'

const route = useRoute()

defineProps<{
  title: string
  subtitle?: string
}>()

const items = [
  { to: '/', label: 'Dashboard' },
  { to: '/tasks', label: 'Tasks' },
  { to: '/calendar', label: 'Calendar' },
  { to: '/settings', label: 'Settings' },
]
</script>
