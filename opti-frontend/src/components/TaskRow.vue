<template>
  <div class="rounded-[28px] bg-white/72 p-5 shadow-[0_18px_50px_rgba(15,23,42,0.07)] ring-1 ring-black/5 backdrop-blur-xl transition duration-200 hover:-translate-y-0.5 hover:shadow-[0_24px_70px_rgba(15,23,42,0.10)] dark:bg-slate-900/80 dark:ring-white/10">
    <div class="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
      <div class="flex min-w-0 flex-1 items-start gap-4">
        <input
          type="checkbox"
          :checked="task.status === 'completed'"
          @change="toggleComplete"
          class="mt-1 h-5 w-5 rounded-full border-slate-300 text-blue-600 focus:ring-blue-500"
        />

        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-2">
            <span class="inline-flex rounded-full px-3 py-1 text-xs font-medium" :class="statusClass">
              {{ prettyStatus }}
            </span>
            <span class="inline-flex rounded-full bg-slate-900 px-3 py-1 text-xs font-medium text-white dark:bg-white dark:text-slate-900">
              {{ priorityLabel }}
            </span>
          </div>

          <h3 class="mt-3 text-xl font-semibold tracking-tight text-slate-950 dark:text-white">
            {{ task.title }}
          </h3>

          <p v-if="task.description" class="mt-2 max-w-2xl text-sm leading-6 text-slate-600 dark:text-slate-400">
            {{ task.description }}
          </p>

          <div class="mt-4 flex flex-wrap items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
            <span>Created {{ formatDate(task.created_at) }}</span>
            <span v-if="task.due_date">Due {{ new Date(task.due_date).toLocaleDateString() }}</span>
          </div>
        </div>
      </div>

      <div class="flex shrink-0 items-center gap-2 lg:ml-6">
        <button
          @click="editTask"
          class="rounded-2xl border border-white/70 bg-white/80 px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-white dark:border-slate-700 dark:bg-slate-950/70 dark:text-slate-200 dark:hover:bg-slate-950"
        >
          Edit
        </button>
        <button
          @click="deleteTask"
          class="rounded-2xl bg-red-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-red-700"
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

const emit = defineEmits<{
  (e: 'complete', id: string): void
  (e: 'edit', task: Task): void
  (e: 'delete', id: string): void
}>()

const prettyStatus = computed(() => props.task.status.replace('_', ' '))

const statusClass = computed(() => {
  if (props.task.status === 'completed') return 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300'
  if (props.task.status === 'in_progress') return 'bg-blue-100 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300'
  return 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
})

const priorityLabel = computed(() => {
  const labels: Record<number, string> = {
    1: 'Priority 1',
    2: 'Priority 2',
    3: 'Priority 3',
    4: 'Priority 4',
    5: 'Priority 5',
  }
  return labels[props.task.priority] || 'Priority 3'
})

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

function toggleComplete() {
  emit('complete', props.task.id)
}

function editTask() {
  emit('edit', props.task)
}

function deleteTask() {
  emit('delete', props.task.id)
}
</script>
