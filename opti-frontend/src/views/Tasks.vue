<template>
  <AppShell title="Tasks" subtitle="Manage tasks, filter the list, and keep the basic workflow tight.">
    <template #actions>
      <button
        @click="openCreateModal"
        class="inline-flex items-center justify-center rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-blue-700"
      >
        New Task
      </button>
    </template>

    <TaskFilters />

    <TaskTable
      class="mt-6"
      :tasks="taskStore.visibleTasks"
      :loading="taskStore.loading"
      :error="taskStore.error"
      @complete="handleCompleteTask"
      @edit="handleEditTask"
      @delete="handleDeleteTask"
    />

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
