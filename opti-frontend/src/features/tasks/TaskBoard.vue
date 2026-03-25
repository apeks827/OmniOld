<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <!-- Header -->
    <div class="px-6 py-4 border-b">
      <div class="flex items-center justify-between">
        <h2 class="text-lg font-medium text-gray-900">{{ t.tasks.boardTitle }}</h2>
        <div class="flex items-center gap-2">
          <button
            @click="fetchTasks()"
            class="px-3 py-2 text-sm text-gray-600 hover:text-gray-900 transition-colors"
            :disabled="loading"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          </button>
        </div>
      </div>
    </div>

    <!-- Loading State -->
    <div v-if="loading && !hasTasks" class="p-8 text-center">
      <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
      <p class="mt-2 text-sm text-gray-600">{{ t.tasks.loading }}</p>
    </div>

    <!-- Error State -->
    <div v-else-if="error" class="p-6 m-4 bg-red-50 border border-red-200 rounded-md">
      <div class="flex items-start">
        <div class="flex-shrink-0">
          <svg class="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
            <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.28 7.22a.75.75 0 00-1.06 1.06L8.94 10l-1.72 1.72a.75.75 0 101.06 1.06L10 11.06l1.72 1.72a.75.75 0 101.06-1.06L11.06 10l1.72-1.72a.75.75 0 00-1.06-1.06L10 8.94 8.28 7.22z" clip-rule="evenodd" />
          </svg>
        </div>
        <div class="ml-3 flex-1">
          <h3 class="text-sm font-medium text-red-800">
            {{ t.tasks.errorTitle }}
          </h3>
          <div class="mt-2 text-sm text-red-700">
            <p>{{ error.message }}</p>
          </div>
          <div class="mt-4">
            <button
              @click="clearError()"
              class="text-sm text-red-800 hover:text-red-900 font-medium"
            >
              {{ t.tasks.errorDismiss }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else-if="!hasTasks" class="p-12 text-center">
      <div class="bg-gray-50 rounded-full p-4 w-16 h-16 mx-auto mb-4 flex items-center justify-center">
        <svg class="h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
        </svg>
      </div>
      <h3 class="text-lg font-medium text-gray-900 mb-1">{{ t.tasks.emptyTitle }}</h3>
      <p class="text-sm text-gray-500 max-w-sm mx-auto">
        {{ t.tasks.emptyDescription }}
      </p>
    </div>

    <!-- Kanban Board -->
    <div v-else class="p-6">
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <!-- Pending Column -->
        <div 
          class="rounded-lg p-4 min-h-[500px] transition-colors"
          :class="getColumnClasses('pending')"
          @dragover.prevent="handleDragOver($event, 'pending')"
          @dragleave="handleDragLeave($event, 'pending')"
          @drop="handleDrop($event, 'pending')"
        >
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-semibold text-gray-900">{{ t.tasks.status.pending }}</h3>
            <span class="bg-gray-200 text-gray-700 text-xs font-medium px-2.5 py-1 rounded-full">
              {{ getTasksByStatus('pending').length }}
            </span>
          </div>
          <div class="space-y-3">
            <TaskCard
              v-for="task in getTasksByStatus('pending')"
              :key="task.id"
              :task="task"
              :is-dragging="draggedTaskId === task.id"
              @drag-start="handleDragStart"
              @click="selectTask(task)"
            />
            <div v-if="getTasksByStatus('pending').length === 0" class="text-center py-8 text-sm text-gray-400">
              {{ t.tasks.column.emptyPending }}
            </div>
          </div>
        </div>

        <!-- In Progress Column -->
        <div 
          class="rounded-lg p-4 min-h-[500px] transition-colors"
          :class="getColumnClasses('in_progress')"
          @dragover.prevent="handleDragOver($event, 'in_progress')"
          @dragleave="handleDragLeave($event, 'in_progress')"
          @drop="handleDrop($event, 'in_progress')"
        >
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-semibold text-gray-900">{{ t.tasks.status.inProgress }}</h3>
            <span class="bg-blue-200 text-blue-700 text-xs font-medium px-2.5 py-1 rounded-full">
              {{ getTasksByStatus('in_progress').length }}
            </span>
          </div>
          <div class="space-y-3">
            <TaskCard
              v-for="task in getTasksByStatus('in_progress')"
              :key="task.id"
              :task="task"
              :is-dragging="draggedTaskId === task.id"
              @drag-start="handleDragStart"
              @click="selectTask(task)"
            />
            <div v-if="getTasksByStatus('in_progress').length === 0" class="text-center py-8 text-sm text-gray-400">
              {{ t.tasks.column.emptyInProgress }}
            </div>
          </div>
        </div>

        <!-- Completed Column -->
        <div 
          class="rounded-lg p-4 min-h-[500px] transition-colors"
          :class="getColumnClasses('completed')"
          @dragover.prevent="handleDragOver($event, 'completed')"
          @dragleave="handleDragLeave($event, 'completed')"
          @drop="handleDrop($event, 'completed')"
        >
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-semibold text-gray-900">{{ t.tasks.status.completed }}</h3>
            <span class="bg-green-200 text-green-700 text-xs font-medium px-2.5 py-1 rounded-full">
              {{ getTasksByStatus('completed').length }}
            </span>
          </div>
          <div class="space-y-3">
            <TaskCard
              v-for="task in getTasksByStatus('completed')"
              :key="task.id"
              :task="task"
              :is-dragging="draggedTaskId === task.id"
              @drag-start="handleDragStart"
              @click="selectTask(task)"
            />
            <div v-if="getTasksByStatus('completed').length === 0" class="text-center py-8 text-sm text-gray-400">
              {{ t.tasks.column.emptyCompleted }}
            </div>
          </div>
        </div>

        <!-- Cancelled Column -->
        <div 
          class="rounded-lg p-4 min-h-[500px] transition-colors"
          :class="getColumnClasses('cancelled')"
          @dragover.prevent="handleDragOver($event, 'cancelled')"
          @dragleave="handleDragLeave($event, 'cancelled')"
          @drop="handleDrop($event, 'cancelled')"
        >
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-semibold text-gray-900">{{ t.tasks.status.cancelled }}</h3>
            <span class="bg-red-200 text-red-700 text-xs font-medium px-2.5 py-1 rounded-full">
              {{ getTasksByStatus('cancelled').length }}
            </span>
          </div>
          <div class="space-y-3">
            <TaskCard
              v-for="task in getTasksByStatus('cancelled')"
              :key="task.id"
              :task="task"
              :is-dragging="draggedTaskId === task.id"
              @drag-start="handleDragStart"
              @click="selectTask(task)"
            />
            <div v-if="getTasksByStatus('cancelled').length === 0" class="text-center py-8 text-sm text-gray-400">
              {{ t.tasks.column.emptyCancelled }}
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { storeToRefs } from 'pinia';
import { useTasksStore } from '@/stores/tasks';
import { useLanguage } from '@/composables/useLanguage';
import TaskCard from './TaskCard.vue';
import type { Task, TaskStatus } from '@/types/task';

const tasksStore = useTasksStore();
const { t } = useLanguage();

// Store state
const { loading, error, tasks, hasTasks } = storeToRefs(tasksStore);

// Drag and drop state
const draggedTaskId = ref<string | null>(null);
const draggedTask = ref<Task | null>(null);
const dragOverColumn = ref<TaskStatus | null>(null);

// Computed
const getTasksByStatus = (status: TaskStatus) => {
  return tasks.value.filter(task => task.status === status);
};

// Actions
const fetchTasks = () => {
  tasksStore.fetchTasks();
};

const selectTask = (task: Task) => {
  tasksStore.fetchTaskById(task.id);
};

const clearError = () => {
  tasksStore.clearError();
};

// Drag and drop handlers
const handleDragStart = (task: Task) => {
  draggedTask.value = task;
  draggedTaskId.value = task.id;
};

const handleDragOver = (event: DragEvent, status: TaskStatus) => {
  event.preventDefault();
  dragOverColumn.value = status;
};

const handleDragLeave = (event: DragEvent, status: TaskStatus) => {
  // Only clear if we're actually leaving the column (not just moving to a child)
  const target = event.currentTarget as HTMLElement;
  const relatedTarget = event.relatedTarget as HTMLElement;
  
  if (!target.contains(relatedTarget)) {
    if (dragOverColumn.value === status) {
      dragOverColumn.value = null;
    }
  }
};

const handleDrop = async (event: DragEvent, newStatus: TaskStatus) => {
  event.preventDefault();
  dragOverColumn.value = null;
  
  if (draggedTask.value && draggedTask.value.status !== newStatus) {
    const taskToUpdate = draggedTask.value;
    const originalStatus = taskToUpdate.status;
    
    // Optimistic update: immediately move the task in the UI
    const taskIndex = tasks.value.findIndex(t => t.id === taskToUpdate.id);
    if (taskIndex !== -1) {
      tasks.value[taskIndex] = { ...taskToUpdate, status: newStatus };
    }

    // Call API
    try {
      const result = await tasksStore.updateTask(taskToUpdate.id, { status: newStatus });
      if (!result) {
        // Rollback on failure
        const rollbackIndex = tasks.value.findIndex(t => t.id === taskToUpdate.id);
        if (rollbackIndex !== -1) {
          tasks.value[rollbackIndex] = { ...taskToUpdate, status: originalStatus };
        }
      }
    } catch (err) {
      // Rollback on error
      const rollbackIndex = tasks.value.findIndex(t => t.id === taskToUpdate.id);
      if (rollbackIndex !== -1) {
        tasks.value[rollbackIndex] = { ...taskToUpdate, status: originalStatus };
      }
    }
  }
  
  // Reset state
  draggedTask.value = null;
  draggedTaskId.value = null;
};

const getColumnClasses = (status: TaskStatus) => {
  const base = 'bg-gray-50 border-2 border-transparent';
  const dragging = dragOverColumn.value === status ? 'border-blue-400 bg-blue-50/50' : '';
  
  return `${base} ${dragging}`;
};
</script>
