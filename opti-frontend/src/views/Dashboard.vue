<template>
  <div class="min-h-screen bg-gray-50 dark:bg-gray-900">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <nav class="mb-8 flex gap-4 border-b border-gray-200 dark:border-gray-700 pb-4">
        <router-link to="/" class="text-blue-600 dark:text-blue-400 font-medium">Dashboard</router-link>
        <router-link to="/tasks" class="text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white">Tasks</router-link>
        <router-link to="/calendar" class="text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white">Calendar</router-link>
        <router-link to="/settings" class="text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white">Settings</router-link>
      </nav>
      
      <h1 class="text-3xl font-bold text-gray-900 dark:text-white mb-8">Dashboard</h1>
      
      <QuickCapture @task-created="handleTaskCreated" />
      
      <DashboardStats :stats="taskStore.stats" class="mt-8" />
      
      <TaskList 
        :tasks="recentTasks" 
        :loading="taskStore.loading"
        @complete="handleComplete"
        @delete="handleDelete"
        class="mt-8"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, computed } from 'vue'
import { RouterLink } from 'vue-router'
import { useTaskStore } from '../stores/tasks'
import QuickCapture from '../components/QuickCapture.vue'
import DashboardStats from '../components/DashboardStats.vue'
import TaskList from '../components/TaskList.vue'

const taskStore = useTaskStore()

const recentTasks = computed(() => taskStore.tasks.slice(0, 10))

onMounted(() => {
  taskStore.fetchTasks()
})

function handleTaskCreated() {
  taskStore.fetchTasks()
}

async function handleComplete(id: string) {
  await taskStore.completeTask(id)
}

async function handleDelete(id: string) {
  await taskStore.deleteTask(id)
}
</script>
