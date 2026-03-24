<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <!-- Header -->
    <div class="px-6 py-4 border-b">
      <div class="flex items-center justify-between">
        <h2 class="text-lg font-medium text-gray-900">Task List</h2>
        <div class="flex items-center gap-2">
          <button
            @click="fetchTasks()"
            class="px-3 py-2 text-sm text-gray-600 hover:text-gray-900 transition-colors"
            :disabled="loading"
          >
            Refresh
          </button>
          <button
            @click="newTask()"
            class="px-4 py-2 text-sm bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
          >
            New Task
          </button>
        </div>
      </div>
    </div>

    <!-- Loading State -->
    <div v-if="loading" class="p-8 text-center">
      <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
      <p class="mt-2 text-sm text-gray-600">Loading tasks...</p>
    </div>

    <!-- Error State -->
    <div v-else-if="error" class="p-6 bg-red-50 border border-red-200 rounded-md">
      <div class="flex items-start">
        <div class="flex-shrink-0">
          <svg class="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
            <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.28 7.22a.75.75 0 00-1.06 1.06L8.94 10l-1.72 1.72a.75.75 0 101.06 1.06L10 11.06l1.72 1.72a.75.75 0 101.06-1.06L11.06 10l1.72-1.72a.75.75 0 00-1.06-1.06L10 8.94 8.28 7.22z" clip-rule="evenodd" />
          </svg>
        </div>
        <div class="ml-3">
          <h3 class="text-sm font-medium text-red-800">
            {{ error.message }}
          </h3>
          <div class="mt-2 text-sm text-red-700">
            <p>Error code: {{ error.code }}</p>
          </div>
          <div class="mt-4">
            <button
              @click="clearError()"
              class="text-sm text-red-800 hover:text-red-900"
            >
              Dismiss
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else-if="!hasTasks" class="p-12 text-center flex flex-col items-center justify-center">
      <div class="bg-gray-50 rounded-full p-4 mb-4">
        <svg class="h-10 w-10 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
        </svg>
      </div>
      <h3 class="text-lg font-medium text-gray-900 mb-1">No tasks yet</h3>
      <p class="mt-1 text-sm text-gray-500 max-w-sm mx-auto mb-6">Create your first task to get started with your workflow and productivity.</p>
      <div>
        <button
          @click="newTask()"
          class="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
        >
          <svg class="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
          </svg>
          Create Task
        </button>
      </div>
    </div>

    <!-- Task List -->
    <div v-else class="divide-y divide-gray-200">
      <div
        v-for="task in tasks"
        :key="task.id"
        class="px-6 py-4 hover:bg-gray-50 transition-colors cursor-pointer"
        :class="{ 'bg-blue-50': currentTask?.id === task.id }"
        @click="selectTask(task)"
      >
        <div class="flex items-start justify-between">
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2">
              <input
                type="checkbox"
                :checked="task.status === 'completed'"
                @click.stop="toggleTaskCompletion(task)"
                class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              />
              <h3 class="text-sm font-medium text-gray-900 truncate">
                {{ task.title }}
              </h3>
            </div>
            
            <p v-if="task.description" class="mt-1 text-sm text-gray-500 line-clamp-2">
              {{ task.description }}
            </p>
            
            <div class="mt-2 flex items-center gap-4 text-xs text-gray-500">
              <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium"
                    :class="priorityClasses[task.priority]">
                {{ task.priority }}
              </span>
              
              <span v-if="task.due_date" class="flex items-center">
                <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                {{ formatDate(task.due_date) }}
              </span>
              
              <span class="flex items-center">
                <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                {{ formatDate(task.created_at) }}
              </span>
            </div>
          </div>
          
          <button
            @click.stop="deleteTask(task)"
            class="ml-4 text-gray-400 hover:text-red-600 transition-colors"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { storeToRefs } from 'pinia';
import { useTasksStore } from '@/stores/tasks';
import type { Task } from '@/types/task';

const tasksStore = useTasksStore();

// Store state
const { loading, error, tasks, currentTask, hasTasks } = storeToRefs(tasksStore);

// Priority styling
const priorityClasses = {
  low: 'bg-green-100 text-green-800',
  medium: 'bg-yellow-100 text-yellow-800',
  high: 'bg-orange-100 text-orange-800',
  urgent: 'bg-red-100 text-red-800'
};

// Actions
const fetchTasks = () => {
  tasksStore.fetchTasks();
};

const selectTask = (task: Task) => {
  tasksStore.fetchTaskById(task.id);
};

const newTask = () => {
  tasksStore.currentTask = null;
};

const toggleTaskCompletion = async (task: Task) => {
  if (task.status === 'completed') {
    await tasksStore.updateTask(task.id, { status: 'pending' });
  } else {
    await tasksStore.completeTask(task.id);
  }
};

const deleteTask = async (task: Task) => {
  if (confirm(`Are you sure you want to delete "${task.title}"?`)) {
    await tasksStore.deleteTask(task.id);
  }
};

const clearError = () => {
  tasksStore.clearError();
};

// Date formatting
const formatDate = (dateString: string) => {
  return new Date(dateString).toLocaleDateString();
};

// Initial load
fetchTasks();
</script>