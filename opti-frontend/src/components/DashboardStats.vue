<template>
  <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
    <div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
      <h3 class="text-sm font-medium text-gray-500 dark:text-gray-400">Total Tasks</h3>
      <p class="mt-2 text-3xl font-bold text-gray-900 dark:text-white">{{ stats.total }}</p>
    </div>
    
    <div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
      <h3 class="text-sm font-medium text-gray-500 dark:text-gray-400">Completed</h3>
      <p class="mt-2 text-3xl font-bold text-green-600 dark:text-green-400">{{ stats.completed }}</p>
    </div>
    
    <div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
      <h3 class="text-sm font-medium text-gray-500 dark:text-gray-400">Pending</h3>
      <p class="mt-2 text-3xl font-bold text-yellow-600 dark:text-yellow-400">{{ stats.pending }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  stats: {
    total: number
    completed: number
    pending: number
  }
}>()
</script>
