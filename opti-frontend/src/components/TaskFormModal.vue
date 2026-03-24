<template>
  <div class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm" v-if="show">
    <div class="bg-white dark:bg-gray-800 rounded-lg shadow-xl w-full max-w-md p-6">
      <div class="flex justify-between items-start mb-4">
        <h2 class="text-xl font-bold text-gray-900 dark:text-white">
          {{ isEdit ? 'Edit Task' : 'New Task' }}
        </h2>
        <button
          @click="closeModal"
          class="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
            <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd" />
          </svg>
        </button>
      </div>

      <form @submit.prevent="onSubmit" class="space-y-4">
        <div>
          <label for="title" class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Title
          </label>
          <input
            v-model="form.title"
            id="title"
            type="text"
            required
            class="border rounded px-3 py-2 w-full text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label for="description" class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Description
          </label>
          <textarea
            v-model="form.description"
            id="description"
            rows="3"
            class="border rounded px-3 py-2 w-full text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          ></textarea>
        </div>

        <div class="flex items-center gap-4">
          <div class="flex-1">
            <label for="priority" class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Priority
            </label>
            <select
              v-model="form.priority"
              id="priority"
              class="border rounded px-3 py-2 w-full text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option v-for="p in [1, 2, 3, 4, 5]" :key="p" :value="p">
                Priority {{ p }}
              </option>
            </select>
          </div>

          <div class="flex-1">
            <label for="due_date" class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Due Date
            </label>
            <input
              v-model="form.due_date"
              id="due_date"
              type="date"
              class="border rounded px-3 py-2 w-full text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        <div class="flex items-center gap-4">
          <div class="flex-1">
            <label for="tags" class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Tags (comma separated)
            </label>
            <input
              v-model="form.tagsString"
              id="tags"
              type="text"
              class="border rounded px-3 py-2 w-full text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="e.g., work, personal, urgent"
            />
          </div>
        </div>

        <div class="flex justify-end pt-2">
          <button
            type="button"
            @click="closeModal"
            class="px-4 py-2 border border-gray-300 rounded hover:bg-gray-50 dark:hover:bg-gray-700"
          >
            Cancel
          </button>
          <button
            type="submit"
            :disabled="loading"
            class="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
          >
            <span v-if="loading" class="animate-spin h-4 w-4 mr-2"></span>
            <span v-else>{{ isEdit ? 'Update' : 'Create' }}</span>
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

const props = defineProps<{
  show: boolean
  task: Task | null
}>()

const emit = defineEmits<{
  (e: 'update:show', show: boolean): void
  (e: 'task-saved'): void
}>()

const taskStore = useTaskStore()

const isEdit = ref(!!props.task)
const loading = ref(false)

// Form state
const form = ref({
  title: '',
  description: '',
  priority: 2 as number,
  due_date: '' as string | null,
  tagsString: '' as string,
})

// Initialize form with task data if editing
if (props.task) {
  form.value.title = props.task.title
  form.value.description = props.task.description || ''
  form.value.priority = props.task.priority
  form.value.due_date = props.task.due_date ? props.task.due_date.split('T')[0] : null
  form.value.tagsString = (props.task.tags || []).join(', ')
}

watch(() => props.task, (newTask) => {
  if (newTask) {
    form.value.title = newTask.title
    form.value.description = newTask.description || ''
    form.value.priority = newTask.priority
    form.value.due_date = newTask.due_date ? newTask.due_date.split('T')[0] : null
    form.value.tagsString = (newTask.tags || []).join(', ')
    isEdit.value = true
  } else {
    // Reset form for new task
    form.value.title = ''
    form.value.description = ''
    form.value.priority = 2
    form.value.due_date = null
    form.value.tagsString = ''
    isEdit.value = false
  }
})

watch(() => props.show, (newShow) => {
  if (!newShow) {
    // Reset form when modal closes
    form.value.title = ''
    form.value.description = ''
    form.value.priority = 2
    form.value.due_date = null
    form.value.tagsString = ''
    isEdit.value = false
  }
})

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
      tags: form.value.tagsString.split(',').map(tag => tag.trim()).filter(tag => tag),
    }

    if (isEdit.value && props.task) {
      await taskStore.updateTask(props.task.id, taskData as any)
    } else {
      await taskStore.createTask(taskData)
    }

    emit('task-saved')
    closeModal()
  } catch (e: any) {
    alert(e.message || 'Failed to save task')
  } finally {
    loading.value = false
  }
}
</script>