<template>
  <div class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
    <div v-if="loading" class="p-10 text-center text-sm text-slate-500 dark:text-slate-400">
      Loading tasks...
    </div>

    <div
      v-else-if="error"
      class="m-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-900/50 dark:bg-red-950/30 dark:text-red-300"
    >
      {{ error }}
    </div>

    <div v-else-if="tasks.length === 0" class="p-10 text-center text-sm text-slate-500 dark:text-slate-400">
      No tasks match the current filters.
    </div>

    <div v-else class="overflow-x-auto">
      <table class="min-w-full divide-y divide-slate-200 dark:divide-slate-800">
        <thead class="bg-slate-50 dark:bg-slate-950/60">
          <tr>
            <th class="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Title</th>
            <th class="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Description</th>
            <th class="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Status</th>
            <th class="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Priority</th>
            <th class="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Due Date</th>
            <th class="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Actions</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-200 bg-white dark:divide-slate-800 dark:bg-slate-900">
          <TaskRow
            v-for="task in tasks"
            :key="task.id"
            :task="task"
            @complete="handleComplete"
            @edit="handleEdit"
            @delete="handleDelete"
          />
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
import TaskRow from './TaskRow.vue'
import type { Task } from '../types'

defineProps<{
  tasks: Task[]
  loading: boolean
  error: string | null
}>()

const emit = defineEmits<{
  (e: 'complete', id: string): void
  (e: 'edit', task: Task): void
  (e: 'delete', id: string): void
}>()

function handleComplete(id: string) {
  emit('complete', id)
}

function handleEdit(task: Task) {
  emit('edit', task)
}

function handleDelete(id: string) {
  emit('delete', id)
}
</script>
