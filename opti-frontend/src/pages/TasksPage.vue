<template>
  <div class="min-h-screen bg-gray-50">
    <!-- Page Header -->
    <div class="px-6 py-8 border-b">
      <div class="max-w-7xl mx-auto">
        <h1 class="text-3xl font-bold text-gray-900">Tasks</h1>
        <p class="mt-2 text-gray-600">Manage your tasks and to-do items</p>
      </div>
    </div>

    <!-- Page Content -->
    <div class="max-w-7xl mx-auto px-6 py-8">
      <div class="grid gap-6">
        <!-- Left Column: Task List -->
        <div class="lg:w-2/3">
          <TaskList />
        </div>

        <!-- Right Column: Task Editor -->
        <div class="lg:w-1/3">
          <TaskEditor />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import TaskList from '@/features/tasks/TaskList.vue';
import TaskEditor from '@/features/tasks/TaskEditor.vue';
// TasksPage.vue - Composition only
// Composes TaskList and TaskEditor components
// No direct HTTP calls, no business logic
</script>