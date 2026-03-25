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
        <QuickTaskCapture @created="refreshAll" />
      </div>

      <!-- Inbox Feed -->
      <div class="mb-6">
        <InboxFeed @created="refreshAll" />
      </div>

      <!-- View Toggle -->
      <div class="flex items-center justify-between mb-6">
        <div class="flex items-center gap-4">
          <button
            @click="currentView = 'list'"
            class="px-4 py-2 text-sm rounded-md transition-colors"
            :class="currentView === 'list' 
              ? 'bg-blue-600 text-white' 
              : 'bg-gray-200 text-gray-700 hover:bg-gray-300'"
          >
            List View
          </button>
          <button
            @click="currentView = 'board'"
            class="px-4 py-2 text-sm rounded-md transition-colors"
            :class="currentView === 'board' 
              ? 'bg-blue-600 text-white' 
              : 'bg-gray-200 text-gray-700 hover:bg-gray-300'"
          >
            Board View
          </button>
        </div>
        <div class="flex items-center gap-2">
          <label class="flex items-center text-sm text-gray-700">
            <input
              v-model="showCompleted"
              type="checkbox"
              class="mr-2 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
            />
            Show Completed
          </label>
        </div>
      </div>

      <div class="grid gap-6 lg:grid-cols-3">
        <!-- Left Column: Task List or Board -->
        <div class="lg:col-span-2">
          <TaskList v-if="currentView === 'list'" />
          <TaskBoard v-else />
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
import { ref, onMounted } from 'vue';
import { useRoute } from 'vue-router';
import { useTasksStore } from '@/stores/tasks';
import { useInboxStore } from '@/stores/inbox';
import TaskList from '@/features/tasks/TaskList.vue';
import TaskBoard from '@/features/tasks/TaskBoard.vue';
import TaskEditor from '@/features/tasks/TaskEditor.vue';
import QuickTaskCapture from '@/components/inbox/QuickTaskCapture.vue';
import InboxFeed from '@/components/inbox/InboxFeed.vue';

const route = useRoute();
const currentView = ref<'list' | 'board'>('board');
const showCompleted = ref(false);

const tasksStore = useTasksStore();
const inboxStore = useInboxStore();

const refreshAll = async () => {
  await Promise.all([
    tasksStore.fetchTasks(),
    inboxStore.fetchInboxItems()
  ]);
};

onMounted(async () => {
  await tasksStore.fetchTasks();
  
  const taskId = route.query.task as string | undefined;
  if (taskId) {
    await tasksStore.fetchTaskById(taskId);
  }
});
</script>
