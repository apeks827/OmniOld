<template>
  <div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
    <h2 class="text-xl font-semibold text-gray-900 dark:text-white mb-4">Quick Capture</h2>
    
    <form @submit.prevent="handleSubmit">
      <div class="space-y-4">
        <div>
          <input
            v-model="title"
            type="text"
            placeholder="What needs to be done?"
            class="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
            required
          />
        </div>
        
        <div class="flex gap-4">
          <select
            v-model.number="priority"
            class="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg dark:bg-gray-700 dark:text-white"
          >
            <option :value="1">Highest</option>
            <option :value="2">High</option>
            <option :value="3">Medium</option>
            <option :value="4">Low</option>
            <option :value="5">Lowest</option>
          </select>
          
          <button
            type="submit"
            :disabled="loading"
            class="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
          >
            {{ loading ? 'Adding...' : 'Add Task' }}
          </button>
        </div>
      </div>
    </form>
    
    <p v-if="error" class="mt-2 text-red-600 dark:text-red-400">{{ error }}</p>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useTaskStore } from '../stores/tasks'

const emit = defineEmits(['task-created'])

const taskStore = useTaskStore()
const title = ref('')
const priority = ref<number>(3)
const loading = ref(false)
const error = ref<string | null>(null)

async function handleSubmit() {
  if (!title.value.trim()) return
  
  loading.value = true
  error.value = null
  
  try {
    await taskStore.createTask({
      title: title.value,
      priority: priority.value,
    })
    
    title.value = ''
    priority.value = 3
    emit('task-created')
  } catch (e: any) {
    error.value = e.message || 'Failed to create task'
  } finally {
    loading.value = false
  }
}
</script>
