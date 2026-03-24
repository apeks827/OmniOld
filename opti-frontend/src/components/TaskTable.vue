<template>
  <div class="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden">
    <div v-if="loading" class="p-6 text-center text-gray-500 dark:text-gray-400">
      Loading tasks...
    </div>
    
    <div v-else-if="error" class="p-6 bg-red-50 dark:bg-red-900/20 border-l-4 border-red-500 dark:border-red-400 text-red-700 dark:text-red-300">
      {{ error }}
    </div>
    
    <div v-else-if="tasks.length === 0" class="p-6 text-center text-gray-500 dark:text-gray-400">
      No tasks match the current filters.
    </div>
    
    <table v-else class="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
      <thead class="bg-gray-50 dark:bg-gray-700">
        <tr>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
            Title
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
            Description
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
            Status
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
            Priority
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
            Due Date
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
            Actions
          </th>
        </tr>
      </thead>
      <tbody class="bg-white dark:bg-gray-800 divide-y divide-gray-200 dark:divide-gray-700">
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
</template>

<script setup lang="ts">
import TaskRow from './TaskRow.vue'
import type { Task } from '../types'

const props = defineProps<{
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