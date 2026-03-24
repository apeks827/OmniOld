<template>
  <div class="grid grid-cols-1 gap-5 lg:grid-cols-3">
    <div class="rounded-[28px] bg-white/72 p-6 shadow-[0_20px_60px_rgba(15,23,42,0.08)] ring-1 ring-black/5 backdrop-blur-xl dark:bg-slate-900/80 dark:ring-white/10">
      <div class="text-sm font-medium text-slate-500 dark:text-slate-400">Total Tasks</div>
      <div class="mt-4 text-4xl font-semibold tracking-tight text-slate-950 dark:text-white">{{ stats.total }}</div>
      <div class="mt-3 text-sm text-slate-500 dark:text-slate-400">All captured work in the system.</div>
    </div>

    <div class="rounded-[28px] bg-gradient-to-br from-emerald-500 to-emerald-600 p-6 text-white shadow-[0_20px_60px_rgba(16,185,129,0.28)]">
      <div class="text-sm font-medium text-emerald-50/85">Completed</div>
      <div class="mt-4 text-4xl font-semibold tracking-tight">{{ stats.completed }}</div>
      <div class="mt-3 text-sm text-emerald-50/85">Tasks already closed out.</div>
    </div>

    <div class="rounded-[28px] bg-white/72 p-6 shadow-[0_20px_60px_rgba(15,23,42,0.08)] ring-1 ring-black/5 backdrop-blur-xl dark:bg-slate-900/80 dark:ring-white/10">
      <div class="text-sm font-medium text-slate-500 dark:text-slate-400">Pending</div>
      <div class="mt-4 text-4xl font-semibold tracking-tight text-slate-950 dark:text-white">{{ stats.pending }}</div>
      <div class="mt-3 text-sm text-slate-500 dark:text-slate-400">Open items still needing attention.</div>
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
