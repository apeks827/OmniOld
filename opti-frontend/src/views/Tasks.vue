<template>
  <div class="min-h-screen bg-gray-50 dark:bg-gray-900">
    <div class="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <nav class="mb-8 flex gap-4 border-b border-gray-200 pb-4 dark:border-gray-700">
        <router-link to="/" class="text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white">Dashboard</router-link>
        <router-link to="/tasks" class="font-medium text-blue-600 dark:text-blue-400">Tasks</router-link>
        <router-link to="/calendar" class="text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white">Calendar</router-link>
        <router-link to="/settings" class="text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white">Settings</router-link>
      </nav>

      <div class="mb-6">
        <h1 class="text-3xl font-bold text-gray-900 dark:text-white">Tasks</h1>
        <p class="mt-2 text-gray-600 dark:text-gray-400">Manage your tasks</p>
      </div>

      <TaskFilters @open-create-modal="openCreateModal" />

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
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { useTaskStore } from '../stores/tasks'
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
