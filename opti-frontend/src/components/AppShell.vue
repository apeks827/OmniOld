<template>
  <div class="min-h-screen text-slate-900 dark:text-slate-100">
    <header class="sticky top-0 z-30 border-b border-white/40 bg-white/55 backdrop-blur-2xl dark:border-slate-800/80 dark:bg-slate-950/70">
      <div class="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <div class="flex items-center gap-4">
          <div class="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/70 shadow-[0_10px_30px_rgba(15,23,42,0.08)] ring-1 ring-black/5 backdrop-blur dark:bg-slate-900/80 dark:ring-white/10">
            <span class="text-sm font-semibold tracking-wide text-slate-900 dark:text-white">O</span>
          </div>
          <div>
            <div class="text-sm font-semibold tracking-tight">Opti</div>
            <div class="text-xs text-slate-500 dark:text-slate-400">Personal OS</div>
          </div>
        </div>

        <nav class="flex items-center gap-1 rounded-2xl bg-white/65 p-1.5 shadow-[0_10px_30px_rgba(15,23,42,0.06)] ring-1 ring-black/5 backdrop-blur dark:bg-slate-900/75 dark:ring-white/10">
          <router-link
            v-for="item in items"
            :key="item.to"
            :to="item.to"
            class="rounded-xl px-4 py-2 text-sm font-medium transition-all duration-150"
            :class="route.path === item.to
              ? 'bg-slate-900 text-white shadow-sm dark:bg-white dark:text-slate-900'
              : 'text-slate-600 hover:bg-white/80 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/80 dark:hover:text-white'"
          >
            {{ item.label }}
          </router-link>
        </nav>
      </div>
    </header>

    <main class="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <section class="mb-10 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p class="mb-3 text-xs font-semibold uppercase tracking-[0.22em] text-slate-400 dark:text-slate-500">Personal productivity</p>
          <h1 class="text-4xl font-semibold tracking-tight text-slate-950 sm:text-5xl dark:text-white">{{ title }}</h1>
          <p v-if="subtitle" class="mt-3 max-w-2xl text-base leading-7 text-slate-600 dark:text-slate-400">
            {{ subtitle }}
          </p>
        </div>
        <div v-if="$slots.actions" class="flex items-center gap-3">
          <slot name="actions" />
        </div>
      </section>

      <slot />
    </main>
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
