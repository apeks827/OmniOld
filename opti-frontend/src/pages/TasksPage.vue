<template>
  <div class="min-h-screen bg-gray-50 pb-16 md:pb-0">
    <!-- Page Header -->
    <div class="px-4 sm:px-6 py-6 border-b">
      <div class="max-w-7xl mx-auto">
        <h1 class="text-2xl sm:text-3xl font-bold text-gray-900">Tasks</h1>
        <p class="mt-2 text-gray-600 text-sm sm:text-base">Manage your tasks and to-do items</p>
      </div>
    </div>

    <!-- Page Content -->
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-6">
      <!-- Quick Task Capture -->
      <div class="mb-6">
        <QuickTaskCapture />
      </div>

      <div class="grid gap-6 lg:grid-cols-3">
        <!-- Left Column: Task List -->
        <div class="lg:col-span-2">
          <TaskList />
        </div>

        <!-- Right Column: Task Editor -->
        <div class="lg:col-span-1">
          <TaskEditor />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import TaskList from '@/features/tasks/TaskList.vue';
import TaskEditor from '@/features/tasks/TaskEditor.vue';
import QuickTaskCapture from '@/components/inbox/QuickTaskCapture.vue';
// TasksPage.vue - Composition only
// Composes TaskList and TaskEditor components
// No direct HTTP calls, no business logic
</script>