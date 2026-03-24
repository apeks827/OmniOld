<template>
  <div class="rounded-[24px] bg-white/80 p-5 shadow-[0_14px_40px_rgba(15,23,42,0.06)] ring-1 ring-black/5 backdrop-blur-xl transition hover:-translate-y-0.5 dark:bg-slate-950/65 dark:ring-white/10">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
      <div class="flex-1">
        <div class="flex flex-wrap items-center gap-2">
          <span :class="['inline-flex rounded-full px-3 py-1 text-xs font-medium', priorityClass]">
            {{ priorityLabel }}
          </span>
          <span class="text-xs uppercase tracking-wide text-slate-400 dark:text-slate-500">{{ statusLabel }}</span>
        </div>

        <h3 :class="['mt-3 text-lg font-semibold tracking-tight', task.status === 'completed' ? 'text-slate-400 line-through dark:text-slate-500' : 'text-slate-950 dark:text-white']">
          {{ task.title }}
        </h3>

        <p v-if="task.description" class="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-400">
          {{ task.description }}
        </p>

        <div class="mt-3 text-xs text-slate-500 dark:text-slate-400">
          Created {{ formatDate(task.created_at) }}
        </div>
      </div>

      <div class="flex items-center gap-2 sm:ml-4">
        <button
          v-if="task.status !== 'completed'"
          @click="$emit('complete')"
          class="rounded-2xl bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-black dark:bg-white dark:text-slate-900 dark:hover:bg-slate-100"
        >
          Complete
        </button>

        <button
          @click="$emit('delete')"
          class="rounded-2xl bg-red-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-red-700"
        >
          Delete
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { Task } from '../types'

const props = defineProps<{ task: Task }>()

defineEmits(['complete', 'delete'])

const priorityLabel = computed(() => {
  const labels: Record<number, string> = {
    1: 'Highest',
    2: 'High',
    3: 'Medium',
    4: 'Low',
    5: 'Lowest',
  }
  return labels[props.task.priority] || 'Medium'
})

const priorityClass = computed(() => {
  if (props.task.priority <= 2) return 'bg-red-100 text-red-700 dark:bg-red-950/40 dark:text-red-300'
  if (props.task.priority === 3) return 'bg-amber-100 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300'
  return 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300'
})

const statusLabel = computed(() => props.task.status.replace('_', ' '))

function formatDate(dateString: string) {
  const date = new Date(dateString)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const days = Math.floor(diff / (1000 * 60 * 60 * 24))
  if (days === 0) return 'today'
  if (days === 1) return 'yesterday'
  if (days < 7) return `${days} days ago`
  return date.toLocaleDateString()
}
</script>
