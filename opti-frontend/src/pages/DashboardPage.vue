<template>
  <div class="px-4 sm:px-6 py-6 pb-16 md:pb-6">
    <div class="mb-6">
      <h1 class="text-2xl font-semibold text-gray-900">{{ t.dashboard.title }}</h1>
      <p class="mt-2 text-sm sm:text-base text-gray-600">{{ t.dashboard.subtitle }}</p>
    </div>

    <div class="mb-8">
      <QuickTaskCapture />
    </div>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
      <div class="bg-white rounded-lg shadow-sm border p-6">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-sm font-medium text-gray-600">{{ t.dashboard.totalTasks }}</p>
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
            <p class="text-sm font-medium text-gray-600">{{ t.dashboard.pending }}</p>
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
            <p class="text-sm font-medium text-gray-600">{{ t.dashboard.completed }}</p>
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

    <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
      <AdaptiveSuggestionsWidget />

      <div class="bg-white rounded-lg shadow-sm border">
        <div class="px-6 py-4 border-b">
          <div class="flex items-center justify-between">
            <h2 class="text-lg font-medium text-gray-900">{{ t.dashboard.recentTasks }}</h2>
            <router-link
              to="/tasks"
              class="text-sm text-blue-600 hover:text-blue-700 font-medium"
            >
              {{ t.common.viewAll }} →
            </router-link>
          </div>
        </div>

        <div v-if="tasksStore.loading" class="px-6 py-12 flex flex-col items-center justify-center text-gray-500">
          <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mb-4"></div>
          <p>{{ t.dashboard.loadingTasks }}</p>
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
              {{ t.common.tryAgain }}
            </button>
          </div>
        </div>

        <div v-else-if="!tasksStore.hasTasks" class="px-6 py-12 flex flex-col items-center justify-center text-center">
          <div class="bg-gray-50 rounded-full p-4 mb-4">
            <svg class="h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
            </svg>
          </div>
          <h3 class="text-lg font-medium text-gray-900 mb-1">{{ t.dashboard.noTasksTitle }}</h3>
          <p class="text-gray-500 max-w-sm mb-6">{{ t.dashboard.noTasksDescription }}</p>
          <router-link
            to="/tasks"
            class="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors font-medium shadow-sm"
          >
            <svg class="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
            </svg>
            {{ t.dashboard.createTask }}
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
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useTasksStore } from '@/stores/tasks'
import { useLanguage } from '@/composables/useLanguage'
import type { Task } from '@/types/task'
import QuickTaskCapture from '@/components/inbox/QuickTaskCapture.vue'
import AdaptiveSuggestionsWidget from '@/components/dashboard/AdaptiveSuggestionsWidget.vue'

const router = useRouter()
const tasksStore = useTasksStore()
const { t, currentLanguage } = useLanguage()

const recentTasks = computed(() => tasksStore.tasks.slice(0, 5))

const priorityClass = (priority: string) => {
  const classes = {
    low: 'bg-gray-100 text-gray-700',
    medium: 'bg-blue-100 text-blue-700',
    high: 'bg-orange-100 text-orange-700',
    urgent: 'bg-red-100 text-red-700'
  }
  return classes[priority as keyof typeof classes] || classes.medium
}

const formatDate = (dateString: string) => {
  const locale = currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US'
  return new Date(dateString).toLocaleDateString(locale, {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  })
}

const loadTasks = async () => {
  await tasksStore.fetchTasks()
}

const goToTask = (taskId: string) => {
  router.push('/tasks')
  tasksStore.currentTask = tasksStore.tasks.find((task) => task.id === taskId) || null
}

const toggleTaskComplete = async (task: Task) => {
  if (task.status === 'completed') {
    await tasksStore.updateTask(task.id, { status: 'pending' })
  } else {
    await tasksStore.completeTask(task.id)
  }
}

onMounted(() => {
  if (!tasksStore.hasTasks) {
    loadTasks()
  }
})
</script>
