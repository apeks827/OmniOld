<template>
  <div class="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
    <div class="mb-4 flex items-center justify-between">
      <div>
        <h2 class="text-lg font-semibold">Quick Capture</h2>
        <p class="mt-1 text-sm text-slate-500 dark:text-slate-400">Capture a task fast without leaving the dashboard.</p>
      </div>
    </div>

    <form @submit.prevent="handleSubmit" class="space-y-4">
      <div>
        <input
          v-model="title"
          type="text"
          placeholder="What needs to be done?"
          class="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          required
        />
      </div>

      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <select
          v-model.number="priority"
          class="rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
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
          class="inline-flex items-center justify-center rounded-xl bg-blue-600 px-5 py-3 text-sm font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {{ loading ? 'Adding...' : 'Add Task' }}
        </button>
      </div>
    </form>

    <p v-if="error" class="mt-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-900/50 dark:bg-red-950/30 dark:text-red-300">
      {{ error }}
    </p>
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
    error.value = e?.response?.data?.detail || e.message || 'Failed to create task'
  } finally {
    loading.value = false
  }
}
</script>
