<template>
  <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
    <div class="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div class="text-sm font-medium text-slate-500 dark:text-slate-400">Total Tasks</div>
      <div class="mt-3 text-3xl font-bold tracking-tight">{{ stats.total }}</div>
    </div>

    <div class="rounded-2xl border border-emerald-200 bg-white p-6 shadow-sm dark:border-emerald-900/60 dark:bg-slate-900">
      <div class="text-sm font-medium text-slate-500 dark:text-slate-400">Completed</div>
      <div class="mt-3 text-3xl font-bold tracking-tight text-emerald-600 dark:text-emerald-400">{{ stats.completed }}</div>
    </div>

    <div class="rounded-2xl border border-amber-200 bg-white p-6 shadow-sm dark:border-amber-900/60 dark:bg-slate-900">
      <div class="text-sm font-medium text-slate-500 dark:text-slate-400">Pending</div>
      <div class="mt-3 text-3xl font-bold tracking-tight text-amber-600 dark:text-amber-400">{{ stats.pending }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  stats: {
    total: number
    completed: number
    pending: number
  }
}>()
</script>
