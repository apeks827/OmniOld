<template>
  <div class="grid grid-cols-1 gap-4 xl:grid-cols-3">
    <div class="rounded-[28px] bg-slate-50/95 p-6 ring-1 ring-black/5 dark:bg-slate-950/55 dark:ring-white/10">
      <div class="text-sm font-medium text-slate-500 dark:text-slate-400">Total Tasks</div>
      <div class="mt-4 text-4xl font-semibold tracking-tight text-slate-950 dark:text-white">{{ stats.total }}</div>
      <div class="mt-3 text-sm text-slate-500 dark:text-slate-400">Everything currently tracked.</div>
    </div>

    <div class="rounded-[28px] bg-slate-900 p-6 text-white shadow-[0_18px_40px_rgba(15,23,42,0.18)] dark:bg-white dark:text-slate-900">
      <div class="text-sm font-medium text-white/70 dark:text-slate-500">Completed</div>
      <div class="mt-4 text-4xl font-semibold tracking-tight">{{ stats.completed }}</div>
      <div class="mt-3 text-sm text-white/70 dark:text-slate-500">Closed and done.</div>
    </div>

    <div class="rounded-[28px] bg-slate-50/95 p-6 ring-1 ring-black/5 dark:bg-slate-950/55 dark:ring-white/10">
      <div class="text-sm font-medium text-slate-500 dark:text-slate-400">Pending</div>
      <div class="mt-4 text-4xl font-semibold tracking-tight text-slate-950 dark:text-white">{{ stats.pending }}</div>
      <div class="mt-3 text-sm text-slate-500 dark:text-slate-400">Still waiting for attention.</div>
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
