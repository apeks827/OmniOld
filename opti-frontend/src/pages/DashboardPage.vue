<template>
  <div class="px-4 sm:px-6 py-6 pb-16 md:pb-6">
    <div class="mb-6">
      <h1 class="text-2xl font-semibold text-gray-900">Dashboard</h1>
      <p class="mt-2 text-sm sm:text-base text-gray-600">Overview of your tasks and productivity</p>
    </div>

    <!-- Stats Grid -->
    <div class="mb-8">
      <QuickTaskCapture />
    </div>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
      <div class="bg-white rounded-lg shadow-sm border p-6">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-sm font-medium text-gray-600">Total Tasks</p>
            <p class="mt-2 text-3xl font-semibold text-gray-900">{{ tasksStore.total }}</p>
          </div>
          <div class="p-3 bg-blue-100 rounded-lg">
            <svg class="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
          </div>
        </div>
      </div>

      <div class="bg-white rounded-lg shadow-sm border p-6">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-sm font-medium text-gray-600">Pending</p>
            <p class="mt-2 text-3xl font-semibold text-orange-600">{{ tasksStore.pendingTasks.length }}</p>
          </div>
          <div class="p-3 bg-orange-100 rounded-lg">
            <svg class="w-6 h-6 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
        </div>
      </div>

      <div class="bg-white rounded-lg shadow-sm border p-6">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-sm font-medium text-gray-600">Completed</p>
            <p class="mt-2 text-3xl font-semibold text-green-600">{{ tasksStore.completedTasks.length }}</p>
          </div>
          <div class="p-3 bg-green-100 rounded-lg">
            <svg class="w-6 h-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
        </div>
      </div>
    </div>

    <!-- AI Suggestions Widget -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
      <div class="bg-white rounded-lg shadow-sm border">
        <div class="px-6 py-4 border-b">
          <div class="flex items-center justify-between">
            <h2 class="text-lg font-medium text-gray-900">AI Suggestions</h2>
            <router-link 
              to="/suggestions" 
              class="text-sm text-blue-600 hover:text-blue-700 font-medium"
            >
              View all →
            </router-link>
          </div>
        </div>

        <div v-if="suggestionsStore.loading" class="px-6 py-8 flex flex-col items-center justify-center text-gray-500">
          <div class="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600 mb-2"></div>
          <p class="text-sm">Loading suggestions...</p>
        </div>

        <div v-else-if="suggestionsStore.error" class="px-6 py-6">
          <div class="bg-red-50 border border-red-200 rounded-lg p-4 text-center">
            <p class="text-red-700 text-sm">{{ suggestionsStore.error }}</p>
            <button 
              @click="loadSuggestions"
              class="mt-2 px-3 py-1 bg-red-100 text-red-700 text-xs font-medium rounded hover:bg-red-200 transition-colors"
            >
              Try Again
            </button>
          </div>
        </div>

        <div v-else-if="suggestionsStore.pendingCount === 0" class="px-6 py-8 text-center">
          <div class="bg-gray-50 rounded-full p-3 mb-3 mx-auto w-12 h-12">
            <svg class="w-6 h-6 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <h3 class="text-sm font-medium text-gray-900 mb-1">No new suggestions</h3>
          <p class="text-xs text-gray-500 max-w-xs mx-auto">Check back later for smart recommendations to optimize your workflow.</p>
        </div>

        <div v-else class="divide-y">
          <div 
            v-for="suggestion in suggestionsStore.pendingSuggestions.slice(0, 3)"
            :key="suggestion.id"
            class="px-6 py-4"
          >
            <div class="flex items-start justify-between">
              <div class="flex-1">
                <h3 class="text-sm font-medium text-gray-900 mb-1">{{ suggestion.title }}</h3>
                <p v-if="suggestion.description" class="text-xs text-gray-600 mb-2">
                  {{ suggestion.description }}
                </p>
                <div class="flex items-center gap-2">
                  <span 
                    class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium"
                    :class="typeBadgeClass(suggestion.type)"
                  >
                    {{ suggestion.type.replace('_', ' ') }}
                  </span>
                  <span 
                    class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium"
                    :class="priorityBadgeClass(suggestion.priority)"
                  >
                    {{ suggestion.priority }}
                  </span>
                </div>
              </div>
              <div class="flex gap-1 ml-4">
                <button
                  @click="acceptSuggestion(suggestion.id)"
                  class="inline-flex items-center p-1 border border-transparent text-xs font-medium rounded text-green-600 hover:bg-green-50 focus:outline-none"
                >
                  ✓
                </button>
                <button
                  @click="rejectSuggestion(suggestion.id)"
                  class="inline-flex items-center p-1 border border-gray-300 text-xs font-medium rounded text-gray-500 hover:bg-gray-50 focus:outline-none"
                >
                  ✕
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Recent Tasks -->
      <div class="bg-white rounded-lg shadow-sm border">
        <div class="px-6 py-4 border-b">
          <div class="flex items-center justify-between">
            <h2 class="text-lg font-medium text-gray-900">Recent Tasks</h2>
            <router-link 
              to="/tasks" 
              class="text-sm text-blue-600 hover:text-blue-700 font-medium"
            >
              View all →
            </router-link>
          </div>
        </div>

        <div v-if="tasksStore.loading" class="px-6 py-12 flex flex-col items-center justify-center text-gray-500">
          <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mb-4"></div>
          <p>Loading recent tasks...</p>
        </div>

        <div v-else-if="tasksStore.error" class="px-6 py-8">
          <div class="bg-red-50 border border-red-200 rounded-lg p-6 flex flex-col items-center text-center">
            <svg class="h-8 w-8 text-red-500 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p class="text-red-700 font-medium">{{ tasksStore.error.message }}</p>
            <button 
              @click="loadTasks"
              class="mt-4 px-4 py-2 bg-red-100 text-red-700 font-medium rounded-md hover:bg-red-200 transition-colors"
            >
              Try Again
            </button>
          </div>
        </div>

        <div v-else-if="!tasksStore.hasTasks" class="px-6 py-12 flex flex-col items-center justify-center text-center">
          <div class="bg-gray-50 rounded-full p-4 mb-4">
            <svg class="h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
            </svg>
          </div>
          <h3 class="text-lg font-medium text-gray-900 mb-1">No tasks yet</h3>
          <p class="text-gray-500 max-w-sm mb-6">Create your first task to start organizing your workflow and tracking your progress.</p>
          <router-link 
            to="/tasks" 
            class="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors font-medium shadow-sm"
          >
            <svg class="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
            </svg>
            Create Task
          </router-link>
        </div>

        <div v-else class="divide-y">
          <div 
            v-for="task in recentTasks" 
            :key="task.id"
            class="px-6 py-4 hover:bg-gray-50 cursor-pointer"
            @click="goToTask(task.id)"
          >
            <div class="flex items-start justify-between">
              <div class="flex-1">
                <div class="flex items-center gap-3">
                  <input 
                    type="checkbox" 
                    :checked="task.status === 'completed'"
                    @click.stop="toggleTaskComplete(task)"
                    class="w-4 h-4 text-blue-600 rounded"
                  />
                  <h3 
                    class="font-medium"
                    :class="task.status === 'completed' ? 'text-gray-400 line-through' : 'text-gray-900'"
                  >
                    {{ task.title }}
                  </h3>
                </div>
                <p v-if="task.description" class="mt-1 ml-7 text-sm text-gray-600">
                  {{ task.description }}
                </p>
                <div class="mt-2 ml-7 flex items-center gap-3 text-xs text-gray-500">
                  <span 
                    class="px-2 py-1 rounded"
                    :class="priorityClass(task.priority)"
                  >
                    {{ task.priority }}
                  </span>
                  <span v-if="task.due_date" class="flex items-center gap-1">
                    <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                    </svg>
                    {{ formatDate(task.due_date) }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { useTasksStore } from '@/stores/tasks';
import { useSuggestionsStore } from '@/stores/suggestions';
import type { Task } from '@/types/task';
import QuickTaskCapture from '@/components/inbox/QuickTaskCapture.vue';

const router = useRouter();
const tasksStore = useTasksStore();
const suggestionsStore = useSuggestionsStore();

const recentTasks = computed(() => tasksStore.tasks.slice(0, 5));

const priorityClass = (priority: string) => {
  const classes = {
    low: 'bg-gray-100 text-gray-700',
    medium: 'bg-blue-100 text-blue-700',
    high: 'bg-orange-100 text-orange-700',
    urgent: 'bg-red-100 text-red-700'
  };
  return classes[priority as keyof typeof classes] || classes.medium;
};

const typeBadgeClass = (type: string) => {
  const classes = {
    task: 'bg-blue-100 text-blue-800',
    calendar_slot: 'bg-purple-100 text-purple-800',
    priority_recommendation: 'bg-yellow-100 text-yellow-800',
    deadline_reminder: 'bg-red-100 text-red-800'
  };
  return classes[type as keyof typeof classes];
};

const priorityBadgeClass = (priority: string) => {
  const classes = {
    low: 'bg-gray-100 text-gray-800',
    medium: 'bg-green-100 text-green-800',
    high: 'bg-orange-100 text-orange-800',
    urgent: 'bg-red-100 text-red-800'
  };
  return classes[priority as keyof typeof classes];
};

const formatDate = (dateString: string) => {
  const date = new Date(dateString);
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
};

const loadTasks = async () => {
  await tasksStore.fetchTasks();
};

const loadSuggestions = async () => {
  await suggestionsStore.fetchSuggestions('pending');
};

const goToTask = (taskId: string) => {
  router.push('/tasks');
  tasksStore.currentTask = tasksStore.tasks.find(t => t.id === taskId) || null;
};

const toggleTaskComplete = async (task: Task) => {
  if (task.status === 'completed') {
    await tasksStore.updateTask(task.id, { status: 'pending' });
  } else {
    await tasksStore.completeTask(task.id);
  }
};

const acceptSuggestion = async (id: string) => {
  try {
    await suggestionsStore.acceptSuggestion(id);
  } catch (error) {
    console.error('Failed to accept suggestion:', error);
  }
};

const rejectSuggestion = async (id: string) => {
  try {
    await suggestionsStore.rejectSuggestion(id);
  } catch (error) {
    console.error('Failed to reject suggestion:', error);
  }
};

onMounted(() => {
  if (!tasksStore.hasTasks) {
    loadTasks();
  }
  loadSuggestions();
});
</script>