<template>
  <div class="bg-white dark:bg-gray-800 rounded-lg shadow">
    <div class="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
      <h2 class="text-xl font-semibold text-gray-900 dark:text-white">Recent Tasks</h2>
    </div>
    
    <div v-if="loading" class="p-6 text-center text-gray-500 dark:text-gray-400">
      Loading tasks...
    </div>
    
    <div v-else-if="tasks.length === 0" class="p-6 text-center text-gray-500 dark:text-gray-400">
      No tasks yet. Create your first task above!
    </div>
    
    <div v-else class="divide-y divide-gray-200 dark:divide-gray-700">
      <TaskItem
        v-for="task in tasks"
        :key="task.id"
        :task="task"
        @complete="$emit('complete', task.id)"
        @delete="$emit('delete', task.id)"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Task } from '../types'
import TaskItem from './TaskItem.vue'

defineProps<{
  tasks: Task[]
  loading: boolean
}>()

defineEmits(['complete', 'delete'])
</script>
