<template>
  <tr class="hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
    <td class="px-6 py-4 whitespace-nowrap">
      <div class="flex items-center space-x-3">
        <div class="flex-shrink-0 h-10 w-10">
          <input
            type="checkbox"
            :checked="task.status === 'completed'"
            @change="toggleComplete"
            class="form-checkbox h-4 w-4 text-blue-600 transition duration-150"
          />
        </div>
        <div>
          <p class="text-sm font-medium text-gray-900 dark:text-gray-100">{{ task.title }}</p>
        </div>
      </div>
    </td>
    <td class="px-6 py-4 whitespace-nowrap">
      <p class="text-sm text-gray-500 dark:text-gray-400 line-clamp-2">
        {{ task.description || '-' }}
      </p>
    </td>
    <td class="px-6 py-4 whitespace-nowrap">
      <span
        :class="{
          'px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-green-100 text-green-800':
            task.status === 'completed',
          'px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-yellow-100 text-yellow-800':
            task.status === 'active',
          'px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-gray-100 text-gray-800':
            task.status === 'pending',
        }"
      >
        {{ task.status }}
      </span>
    </td>
    <td class="px-6 py-4 whitespace-nowrap">
      <div class="flex items-center space-x-2">
        <template v-for="priority in [1, 2, 3, 4, 5]" :key="priority">
          <div
            :class="{
              'h-2 w-2 rounded-full':
                true,
              'bg-red-500':
                task.priority >= priority,
              'bg-gray-300':
                task.priority < priority,
            }"
          ></div>
        </template>
      </div>
    </td>
    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
      {{ task.due_date ? new Date(task.due_date).toLocaleDateString() : '-' }}
    </td>
    <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
      <button
        @click="editTask"
        class="text-indigo-600 hover:text-indigo-900 dark:text-indigo-400 dark:hover:text-indigo-200"
      >
        Edit
      </button>
      <button
        @click="deleteTask"
        class="ml-4 text-red-600 hover:text-red-900 dark:text-red-400 dark:hover:text-red-200"
      >
        Delete
      </button>
    </td>
  </tr>
</template>

<script setup lang="ts">
import type { Task } from '../types'

const props = defineProps<{
  task: Task
}>()

const emit = defineEmits<{
  (e: 'complete', id: string): void
  (e: 'edit', task: Task): void
  (e: 'delete', id: string): void
}>()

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