<template>
  <div class="rounded-[32px] bg-white/72 p-7 shadow-[0_24px_80px_rgba(15,23,42,0.10)] ring-1 ring-black/5 backdrop-blur-xl dark:bg-slate-900/80 dark:ring-white/10">
    <div class="mb-6 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h2 class="text-2xl font-semibold tracking-tight text-slate-950 dark:text-white">Quick Capture</h2>
        <p class="mt-1 text-sm leading-6 text-slate-500 dark:text-slate-400">Drop in a task fast. Keep the friction close to zero.</p>
      </div>
      <div class="rounded-full bg-slate-900 px-3 py-1 text-xs font-medium text-white dark:bg-white dark:text-slate-900">Fast input</div>
    </div>

    <form @submit.prevent="handleSubmit" class="space-y-4">
      <div>
        <input
          v-model="title"
          type="text"
          placeholder="What needs to be done?"
          class="w-full rounded-2xl border border-white/70 bg-white/80 px-5 py-4 text-base text-slate-900 shadow-inner outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-white"
          required
        />
      </div>

      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <select
          v-model.number="priority"
          class="rounded-2xl border border-white/70 bg-white/80 px-4 py-3 text-sm text-slate-700 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-slate-200"
        >
          <option :value="1">Highest priority</option>
          <option :value="2">High priority</option>
          <option :value="3">Medium priority</option>
          <option :value="4">Low priority</option>
          <option :value="5">Lowest priority</option>
        </select>

        <button
          type="submit"
          :disabled="loading"
          class="inline-flex items-center justify-center rounded-2xl bg-slate-900 px-6 py-3.5 text-sm font-medium text-white transition hover:scale-[1.01] hover:bg-black disabled:cursor-not-allowed disabled:opacity-60 dark:bg-white dark:text-slate-900 dark:hover:bg-slate-100"
        >
          {{ loading ? 'Adding…' : 'Add Task' }}
        </button>
      </div>
    </form>

    <p v-if="error" class="mt-4 rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 dark:border-red-900/50 dark:bg-red-950/30 dark:text-red-300">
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
