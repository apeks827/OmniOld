<template>
  <tr class="transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60">
    <td class="px-6 py-4 align-top">
      <div class="flex items-start gap-3">
        <input
          type="checkbox"
          :checked="task.status === 'completed'"
          @change="toggleComplete"
          class="mt-1 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
        />
        <div>
          <p class="text-sm font-semibold text-slate-900 dark:text-slate-100">{{ task.title }}</p>
          <p class="mt-1 text-xs text-slate-500 dark:text-slate-400">Created {{ formatDate(task.created_at) }}</p>
        </div>
      </div>
    </td>
    <td class="px-6 py-4 align-top text-sm text-slate-600 dark:text-slate-400">
      <div class="max-w-md whitespace-normal break-words">{{ task.description || '—' }}</div>
    </td>
    <td class="px-6 py-4 align-top">
      <span class="inline-flex rounded-full px-2.5 py-1 text-xs font-medium"
        :class="statusClass"
      >
        {{ task.status }}
      </span>
    </td>
    <td class="px-6 py-4 align-top">
      <div class="flex items-center gap-1.5">
        <template v-for="priority in [1, 2, 3, 4, 5]" :key="priority">
          <div class="h-2.5 w-2.5 rounded-full" :class="task.priority >= priority ? 'bg-blue-600' : 'bg-slate-200 dark:bg-slate-700'"></div>
        </template>
      </div>
    </td>
    <td class="px-6 py-4 align-top text-sm text-slate-600 dark:text-slate-400">
      {{ task.due_date ? new Date(task.due_date).toLocaleDateString() : '—' }}
    </td>
    <td class="px-6 py-4 align-top">
      <div class="flex items-center gap-2">
        <button @click="editTask" class="rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800">
          Edit
        </button>
        <button @click="deleteTask" class="rounded-lg bg-red-600 px-3 py-1.5 text-sm text-white hover:bg-red-700">
          Delete
        </button>
      </div>
    </td>
  </tr>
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

const statusClass = computed(() => {
  if (props.task.status === 'completed') return 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300'
  if (props.task.status === 'in_progress') return 'bg-blue-100 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300'
  return 'bg-amber-100 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300'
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
