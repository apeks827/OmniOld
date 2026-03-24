<template>
  <AppShell title="Dashboard" subtitle="A calm overview of your task flow, with fast capture and the next items that matter.">
    <div class="space-y-6">
      <QuickCapture @task-created="handleTaskCreated" />

      <DashboardStats :stats="taskStore.stats" />

      <TaskList
        :tasks="recentTasks"
        :loading="taskStore.loading"
        @complete="handleComplete"
        @delete="handleDelete"
      />
    </div>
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
const recentTasks = computed(() => taskStore.visibleTasks.slice(0, 6))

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
