<template>
  <div class="px-6 py-4 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
    <div class="flex items-center justify-between">
      <div class="flex-1">
        <div class="flex items-center gap-3">
          <span
            :class="[
              'px-2 py-1 text-xs font-medium rounded',
              priorityClass
            ]"
          >
            {{ priorityLabel }}
          </span>
          
          <h3
            :class="[
              'text-lg font-medium',
              task.status === 'completed' 
                ? 'line-through text-gray-500 dark:text-gray-400' 
                : 'text-gray-900 dark:text-white'
            ]"
          >
            {{ task.title }}
          </h3>
        </div>
        
        <p v-if="task.description" class="mt-1 text-sm text-gray-600 dark:text-gray-400">
          {{ task.description }}
        </p>
        
        <div class="mt-2 flex items-center gap-4 text-xs text-gray-500 dark:text-gray-400">
          <span>{{ statusLabel }}</span>
          <span>Created {{ formatDate(task.created_at) }}</span>
        </div>
      </div>
      
      <div class="flex items-center gap-2 ml-4">
        <button
          v-if="task.status !== 'completed'"
          @click="$emit('complete')"
          class="px-3 py-1 text-sm bg-green-600 text-white rounded hover:bg-green-700"
        >
          Complete
        </button>
        
        <button
          @click="$emit('delete')"
          class="px-3 py-1 text-sm bg-red-600 text-white rounded hover:bg-red-700"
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

const props = defineProps<{
  task: Task
}>()

defineEmits(['complete', 'delete'])

const priorityLabel = computed(() => {
  const labels: Record<number, string> = {
    1: 'Highest',
    2: 'High',
    3: 'Medium',
    4: 'Low',
    5: 'Lowest'
  }
  return labels[props.task.priority] || 'Medium'
})

const priorityClass = computed(() => {
  if (props.task.priority <= 2) {
    return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'
  } else if (props.task.priority === 3) {
    return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200'
  } else {
    return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200'
  }
})

const statusLabel = computed(() => {
  return props.task.status.replace('_', ' ').toUpperCase()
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
</script>
