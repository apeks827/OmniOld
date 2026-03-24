<template>
  <div v-if="show" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4 backdrop-blur-sm">
    <div class="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl dark:border-slate-800 dark:bg-slate-900">
      <div class="mb-5 flex items-start justify-between">
        <div>
          <h2 class="text-xl font-bold">{{ isEdit ? 'Edit Task' : 'New Task' }}</h2>
          <p class="mt-1 text-sm text-slate-500 dark:text-slate-400">{{ isEdit ? 'Update task details.' : 'Create a new task.' }}</p>
        </div>
        <button @click="closeModal" class="rounded-lg p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800 dark:hover:text-slate-300">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
            <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd" />
          </svg>
        </button>
      </div>

      <form @submit.prevent="onSubmit" class="space-y-4">
        <div>
          <label for="title" class="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">Title</label>
          <input v-model="form.title" id="title" type="text" required class="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white" />
        </div>

        <div>
          <label for="description" class="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">Description</label>
          <textarea v-model="form.description" id="description" rows="4" class="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white"></textarea>
        </div>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label for="priority" class="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">Priority</label>
            <select v-model="form.priority" id="priority" class="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white">
              <option v-for="p in [1, 2, 3, 4, 5]" :key="p" :value="p">Priority {{ p }}</option>
            </select>
          </div>

          <div>
            <label for="due_date" class="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">Due Date</label>
            <input v-model="form.due_date" id="due_date" type="date" class="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white" />
          </div>
        </div>

        <div>
          <label for="tags" class="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">Tags (comma separated)</label>
          <input v-model="form.tagsString" id="tags" type="text" placeholder="work, personal, urgent" class="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white" />
        </div>

        <div class="flex justify-end gap-3 pt-2">
          <button type="button" @click="closeModal" class="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800">
            Cancel
          </button>
          <button type="submit" :disabled="loading" class="inline-flex items-center justify-center rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60">
            {{ loading ? (isEdit ? 'Updating...' : 'Creating...') : (isEdit ? 'Update' : 'Create') }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { useTaskStore } from '../stores/tasks'
import type { Task } from '../types'

const props = defineProps<{ show: boolean; task: Task | null }>()
const emit = defineEmits<{ (e: 'update:show', show: boolean): void; (e: 'task-saved'): void }>()

const taskStore = useTaskStore()
const isEdit = ref(!!props.task)
const loading = ref(false)

const form = ref({
  title: '',
  description: '',
  priority: 3 as number,
  due_date: '' as string | null,
  tagsString: '' as string,
})

watch(
  () => props.task,
  (newTask) => {
    if (newTask) {
      form.value.title = newTask.title
      form.value.description = newTask.description || ''
      form.value.priority = newTask.priority
      form.value.due_date = newTask.due_date ? newTask.due_date.split('T')[0] : null
      form.value.tagsString = (newTask.tags || []).join(', ')
      isEdit.value = true
    } else {
      form.value.title = ''
      form.value.description = ''
      form.value.priority = 3
      form.value.due_date = null
      form.value.tagsString = ''
      isEdit.value = false
    }
  },
  { immediate: true },
)

function closeModal() {
  emit('update:show', false)
}

async function onSubmit() {
  if (!form.value.title.trim()) {
    alert('Title is required')
    return
  }

  loading.value = true
  try {
    const taskData = {
      title: form.value.title.trim(),
      description: form.value.description.trim() || undefined,
      priority: form.value.priority,
      due_date: form.value.due_date ? new Date(form.value.due_date).toISOString() : undefined,
      tags: form.value.tagsString.split(',').map((tag) => tag.trim()).filter(Boolean),
    }

    if (isEdit.value && props.task) {
      await taskStore.updateTask(props.task.id, taskData as any)
    } else {
      await taskStore.createTask(taskData)
    }

    emit('task-saved')
    closeModal()
  } catch (e: any) {
    alert(e?.response?.data?.detail || e.message || 'Failed to save task')
  } finally {
    loading.value = false
  }
}
</script>
