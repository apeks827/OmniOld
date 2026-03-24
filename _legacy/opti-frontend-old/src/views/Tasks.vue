<template>
  <AppShell title="Tasks" subtitle="A cleaner, calmer list view for managing tasks without the admin-table feel.">
    <template #actions>
      <button
        @click="openCreateModal"
        class="inline-flex items-center justify-center rounded-2xl bg-slate-900 px-5 py-3 text-sm font-medium text-white transition hover:bg-black dark:bg-white dark:text-slate-900 dark:hover:bg-slate-100"
      >
        New Task
      </button>
    </template>

    <div class="space-y-5">
      <TaskFilters />

      <TaskTable
        :tasks="taskStore.visibleTasks"
        :loading="taskStore.loading"
        :error="taskStore.error"
        @complete="handleCompleteTask"
        @edit="handleEditTask"
        @delete="handleDeleteTask"
      />
    </div>

    <TaskFormModal
      v-model:show="showCreateModal"
      :task="editingTask"
      @update:show="showCreateModal = $event"
      @task-saved="onTaskSaved"
    />
  </AppShell>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useTaskStore } from '../stores/tasks'
import AppShell from '../components/AppShell.vue'
import TaskFilters from '../components/TaskFilters.vue'
import TaskTable from '../components/TaskTable.vue'
import TaskFormModal from '../components/TaskFormModal.vue'
import type { Task } from '../types'

const taskStore = useTaskStore()
const showCreateModal = ref(false)
const editingTask = ref<Task | null>(null)

function openCreateModal() {
  editingTask.value = null
  showCreateModal.value = true
}

async function handleCompleteTask(id: string) {
  try {
    await taskStore.completeTask(id)
  } catch (e: any) {
    alert(e?.response?.data?.detail || e.message || 'Failed to complete task')
  }
}

function handleEditTask(task: Task) {
  editingTask.value = task
  showCreateModal.value = true
}

async function handleDeleteTask(id: string) {
  if (!confirm('Are you sure you want to delete this task?')) return
  try {
    await taskStore.deleteTask(id)
  } catch (e: any) {
    alert(e?.response?.data?.detail || e.message || 'Failed to delete task')
  }
}

async function onTaskSaved() {
  await taskStore.fetchTasks()
}

onMounted(() => {
  taskStore.fetchTasks()
})
</script>
