<template>
  <div class="px-6 py-8">
    <div class="mb-8">
      <h1 class="text-2xl font-semibold text-gray-900">Dashboard</h1>
      <p class="mt-2 text-gray-600">Overview of your tasks and productivity</p>
    </div>

    <!-- Stats Grid -->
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

      <div v-if="tasksStore.loading" class="px-6 py-8 text-center text-gray-500">
        Loading tasks...
      </div>

      <div v-else-if="tasksStore.error" class="px-6 py-8 text-center">
        <p class="text-red-600">{{ tasksStore.error.message }}</p>
        <button 
          @click="loadTasks"
          class="mt-4 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
        >
          Retry
        </button>
      </div>

      <div v-else-if="!tasksStore.hasTasks" class="px-6 py-8 text-center text-gray-500">
        <p>No tasks yet. Create your first task to get started!</p>
        <router-link 
          to="/tasks" 
          class="mt-4 inline-block px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
        >
          Go to Tasks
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
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { useTasksStore } from '@/stores/tasks';
import type { Task } from '@/types/task';

const router = useRouter();
const tasksStore = useTasksStore();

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

const formatDate = (dateString: string) => {
  const date = new Date(dateString);
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
};

const loadTasks = async () => {
  await tasksStore.fetchTasks();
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

onMounted(() => {
  if (!tasksStore.hasTasks) {
    loadTasks();
  }
});
</script>