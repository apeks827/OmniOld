<template>
  <div class="space-y-4">
    <div v-if="loading" class="rounded-[28px] bg-white/72 p-10 text-center text-sm text-slate-500 shadow-[0_20px_60px_rgba(15,23,42,0.08)] ring-1 ring-black/5 backdrop-blur-xl dark:bg-slate-900/80 dark:text-slate-400 dark:ring-white/10">
      Loading tasks...
    </div>

    <div
      v-else-if="error"
      class="rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 dark:border-red-900/50 dark:bg-red-950/30 dark:text-red-300"
    >
      {{ error }}
    </div>

    <div v-else-if="tasks.length === 0" class="rounded-[28px] bg-white/72 p-10 text-center text-sm text-slate-500 shadow-[0_20px_60px_rgba(15,23,42,0.08)] ring-1 ring-black/5 backdrop-blur-xl dark:bg-slate-900/80 dark:text-slate-400 dark:ring-white/10">
      No tasks match the current filters.
    </div>

    <div v-else class="space-y-3">
      <TaskRow
        v-for="task in tasks"
        :key="task.id"
        :task="task"
        @complete="handleComplete"
        @edit="handleEdit"
        @delete="handleDelete"
      />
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
