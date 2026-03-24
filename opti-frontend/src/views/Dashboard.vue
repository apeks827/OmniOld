<template>
  <AppShell title="Dashboard" subtitle="Quick overview of your task system and fast capture for new work.">
    <QuickCapture @task-created="handleTaskCreated" />

    <DashboardStats :stats="taskStore.stats" class="mt-8" />

    <TaskList
      :tasks="recentTasks"
      :loading="taskStore.loading"
      @complete="handleComplete"
      @delete="handleDelete"
      class="mt-8"
    />
  </AppShell>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useTaskStore } from '../stores/tasks'
import AppShell from '../components/AppShell.vue'
import QuickCapture from '../components/QuickCapture.vue'
import DashboardStats from '../components/DashboardStats.vue'
import TaskList from '../components/TaskList.vue'

const taskStore = useTaskStore()
const recentTasks = computed(() => taskStore.visibleTasks.slice(0, 10))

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
