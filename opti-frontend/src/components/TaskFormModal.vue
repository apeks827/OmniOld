<template>
  <div v-if="show" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/45 px-4 backdrop-blur-2xl">
    <div class="w-full max-w-xl rounded-[32px] bg-white/88 p-7 shadow-[0_30px_120px_rgba(15,23,42,0.20)] ring-1 ring-black/5 backdrop-blur-2xl dark:bg-slate-900/92 dark:ring-white/10">
      <div class="mb-6 flex items-start justify-between">
        <div>
          <h2 class="text-2xl font-semibold tracking-tight text-slate-950 dark:text-white">{{ isEdit ? 'Edit Task' : 'New Task' }}</h2>
          <p class="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">{{ isEdit ? 'Adjust the task details and save changes.' : 'Create a new task with a clean, minimal form.' }}</p>
        </div>
        <button @click="closeModal" class="rounded-2xl p-2 text-slate-400 transition hover:bg-white/70 hover:text-slate-600 dark:hover:bg-slate-800 dark:hover:text-slate-300">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
            <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd" />
          </svg>
        </button>
      </div>

      <form @submit.prevent="onSubmit" class="space-y-5">
        <div>
          <label for="title" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">Title</label>
          <input v-model="form.title" id="title" type="text" required class="w-full rounded-2xl border border-white/70 bg-white/85 px-5 py-4 text-base text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-white" />
        </div>

        <div>
          <label for="description" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">Description</label>
          <textarea v-model="form.description" id="description" rows="4" class="w-full rounded-2xl border border-white/70 bg-white/85 px-5 py-4 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-white"></textarea>
        </div>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label for="priority" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">Priority</label>
            <select v-model="form.priority" id="priority" class="w-full rounded-2xl border border-white/70 bg-white/85 px-4 py-3 text-sm text-slate-700 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-slate-200">
              <option v-for="p in [1, 2, 3, 4, 5]" :key="p" :value="p">Priority {{ p }}</option>
            </select>
          </div>

          <div>
            <label for="due_date" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">Due Date</label>
            <input v-model="form.due_date" id="due_date" type="date" class="w-full rounded-2xl border border-white/70 bg-white/85 px-4 py-3 text-sm text-slate-700 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-slate-200" />
          </div>
        </div>

        <div>
          <label for="tags" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">Tags</label>
          <input v-model="form.tagsString" id="tags" type="text" placeholder="work, personal, urgent" class="w-full rounded-2xl border border-white/70 bg-white/85 px-5 py-4 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-white" />
        </div>

        <div class="flex justify-end gap-3 pt-3">
          <button type="button" @click="closeModal" class="rounded-2xl border border-white/70 bg-white/70 px-5 py-3 text-sm font-medium text-slate-700 transition hover:bg-white dark:border-slate-700 dark:bg-slate-950/70 dark:text-slate-200 dark:hover:bg-slate-950">
            Cancel
          </button>
          <button type="submit" :disabled="loading" class="inline-flex items-center justify-center rounded-2xl bg-slate-900 px-5 py-3 text-sm font-medium text-white transition hover:bg-black disabled:cursor-not-allowed disabled:opacity-60 dark:bg-white dark:text-slate-900 dark:hover:bg-slate-100">
            {{ loading ? (isEdit ? 'Updating…' : 'Creating…') : (isEdit ? 'Update' : 'Create') }}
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
