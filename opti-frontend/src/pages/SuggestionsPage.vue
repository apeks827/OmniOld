<template>
  <div class="py-6">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div class="md:flex md:items-center md:justify-between mb-8">
        <div class="flex-1 min-w-0">
          <h1 class="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            {{ t.suggestions.title }}
          </h1>
          <p class="mt-2 text-sm text-gray-500">
            {{ t.suggestions.subtitle }}
          </p>
        </div>
        <div class="mt-4 flex md:mt-0 md:ml-4 gap-2">
          <button
            @click="handleRefresh"
            :disabled="loading"
            class="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
          >
            <svg class="w-4 h-4 mr-2" :class="{ 'animate-spin': loading }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
            </svg>
            {{ t.suggestions.refreshButton }}
          </button>
          <button
            @click="handleGenerate"
            :disabled="loading"
            class="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
          >
            <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path>
            </svg>
            {{ t.suggestions.generateButton }}
          </button>
        </div>
      </div>

      <!-- Date Selector -->
      <div class="mb-6">
        <input
          type="date"
          v-model="selectedDate"
          @change="handleDateChange"
          class="block w-full sm:w-auto px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
        />
      </div>

      <!-- Loading State -->
      <div v-if="loading" class="flex justify-center items-center py-12">
        <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        <p class="ml-4 text-gray-600">{{ t.suggestions.loading }}</p>
      </div>

      <!-- Error State -->
      <div v-else-if="error" class="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded relative mb-6">
        {{ error }}
      </div>

      <!-- No Review State -->
      <div v-else-if="!dailyReview" class="text-center py-12">
        <div class="bg-gray-50 rounded-full p-4 mb-4 mx-auto w-16 h-16 flex items-center justify-center">
          <svg class="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
          </svg>
        </div>
        <p class="text-gray-600 mb-4">{{ t.suggestions.noReview }}</p>
        <button
          @click="handleGenerate"
          class="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
        >
          {{ t.suggestions.generateButton }}
        </button>
      </div>

      <!-- Review Content -->
      <div v-else class="space-y-6">
        <!-- Explanation Section -->
        <div class="bg-white rounded-lg shadow-sm border p-6">
          <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4 mb-4">
            <div>
              <h2 class="text-lg font-semibold text-gray-900">{{ t.suggestions.explanation }}</h2>
              <p class="text-sm text-gray-500 mt-1">
                {{ explanationMetaText }}
              </p>
            </div>
            <div class="flex flex-wrap gap-2">
              <span
                v-if="suggestionsLastGeneratedAtText"
                class="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-blue-50 text-blue-700"
              >
                {{ suggestionsLastGeneratedAtText }}
              </span>
              <span
                v-if="dailyReview.orchestration_run_id"
                class="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700"
              >
                Orchestration-linked
              </span>
            </div>
          </div>

          <p class="text-gray-700 mb-4">{{ dailyReview.summary_text }}</p>
          <div class="flex flex-wrap gap-2 mb-3">
            <span class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-red-100 text-red-800">
              {{ t.suggestions.bottlenecks[dailyReview.primary_bottleneck] }}
            </span>
            <span
              v-for="factor in dailyReview.contributing_factors"
              :key="factor"
              class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-yellow-100 text-yellow-800"
            >
              {{ t.suggestions.bottlenecks[factor] }}
            </span>
          </div>
          <p class="text-sm text-gray-600">
            {{ whySuggestionsExistText }}
          </p>
        </div>

        <!-- Adaptation Candidates -->
        <div class="bg-white rounded-lg shadow-sm border p-6">
          <h2 class="text-lg font-semibold text-gray-900 mb-4">{{ t.suggestions.adaptationCandidates }}</h2>
          <div v-if="pendingAdaptationCandidates.length === 0" class="text-center py-8 text-gray-500">
            {{ t.suggestions.noCandidates }}
          </div>
          <div v-else class="space-y-4">
            <AdaptationCandidateCard
              v-for="candidate in pendingAdaptationCandidates"
              :key="candidate.id"
              :candidate="candidate"
              @accept="handleAcceptAdaptation"
              @dismiss="handleDismissAdaptation"
            />
          </div>
        </div>

        <!-- Task Candidates -->
        <div class="bg-white rounded-lg shadow-sm border p-6">
          <h2 class="text-lg font-semibold text-gray-900 mb-4">{{ t.suggestions.taskCandidates }}</h2>
          <div v-if="pendingTaskCandidates.length === 0" class="text-center py-8 text-gray-500">
            {{ t.suggestions.noCandidates }}
          </div>
          <div v-else class="space-y-4">
            <TaskCandidateCard
              v-for="candidate in pendingTaskCandidates"
              :key="candidate.id"
              :candidate="candidate"
              @accepted="handleTaskAccepted"
              @failed="handleTaskAcceptFailed"
              @dismiss="handleDismissTask"
            />
          </div>
        </div>
      </div>
    </div>
  </div>

  <ToastNotification
    :visible="toastVisible"
    :message="toastMessage"
    :link-to="toastLinkTo"
    :link-text="toastLinkText"
    @close="closeToast"
  />
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useSuggestionsStore } from '@/stores/suggestions'
import { useLanguage } from '@/composables/useLanguage'
import AdaptationCandidateCard from '@/features/suggestions/AdaptationCandidateCard.vue'
import TaskCandidateCard from '@/features/suggestions/TaskCandidateCard.vue'
import ToastNotification from '@/components/common/ToastNotification.vue'

const suggestionsStore = useSuggestionsStore()
const { t, currentLanguage } = useLanguage()

const selectedDate = ref<string>(new Date().toISOString().split('T')[0])

// Toast state
const toastVisible = ref(false)
const toastMessage = ref('')
const toastLinkTo = ref<string | null>(null)
const toastLinkText = ref<string | null>(null)

let toastTimeout: ReturnType<typeof setTimeout> | null = null

function showToast(message: string, linkTo?: string, linkText?: string) {
  if (toastTimeout) {
    clearTimeout(toastTimeout)
  }
  toastMessage.value = message
  toastLinkTo.value = linkTo || null
  toastLinkText.value = linkText || null
  toastVisible.value = true
  
  toastTimeout = setTimeout(() => {
    toastVisible.value = false
  }, 5000)
}

function closeToast() {
  if (toastTimeout) {
    clearTimeout(toastTimeout)
  }
  toastVisible.value = false
}

const dailyReview = computed(() => suggestionsStore.dailyReview)
const pendingAdaptationCandidates = computed(() => suggestionsStore.pendingAdaptationCandidates)
const pendingTaskCandidates = computed(() => suggestionsStore.pendingTaskCandidates)
const loading = computed(() => suggestionsStore.loading)
const error = computed(() => suggestionsStore.error)

const suggestionsLastGeneratedAtText = computed(() => {
  if (!dailyReview.value?.last_suggestions_generated_at) return null

  const generated = new Date(dailyReview.value.last_suggestions_generated_at)
  const now = new Date()
  const diffMs = now.getTime() - generated.getTime()
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
  const diffMinutes = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60))

  if (currentLanguage.value === 'ru') {
    if (diffHours < 1) {
      return diffMinutes < 5 ? 'Только что сгенерировано' : `Сгенерировано ${diffMinutes} мин назад`
    }
    if (diffHours < 24) {
      return `Сгенерировано ${diffHours} ч назад`
    }
    return `Сгенерировано ${generated.toLocaleDateString('ru-RU')}`
  }

  if (diffHours < 1) {
    return diffMinutes < 5 ? 'Just generated' : `Generated ${diffMinutes} min ago`
  }
  if (diffHours < 24) {
    return `Generated ${diffHours}h ago`
  }
  return `Generated ${generated.toLocaleDateString('en-US')}`
})

const explanationMetaText = computed(() => {
  if (currentLanguage.value === 'ru') {
    return 'Анализ выполнения и выявленные узкие места'
  }
  return 'Execution analysis and identified bottlenecks'
})

const whySuggestionsExistText = computed(() => {
  if (!dailyReview.value) return ''
  
  const bottleneck = t.value.suggestions.bottlenecks[dailyReview.value.primary_bottleneck]
  
  if (currentLanguage.value === 'ru') {
    return `Эти рекомендации основаны на выявленном узком месте: ${bottleneck}`
  }
  return `These suggestions are based on the identified bottleneck: ${bottleneck}`
})

async function handleRefresh() {
  await suggestionsStore.fetchDailyReview(selectedDate.value)
}

async function handleGenerate() {
  await suggestionsStore.generateDailyReview(selectedDate.value, currentLanguage.value)
}

async function handleDateChange() {
  await suggestionsStore.fetchDailyReview(selectedDate.value)
}

async function handleAcceptAdaptation(id: string) {
  await suggestionsStore.acceptAdaptationCandidate(id)
}

async function handleDismissAdaptation(id: string) {
  await suggestionsStore.dismissAdaptationCandidate(id)
}

async function handleTaskAccepted(payload: { taskId: string; title: string; duplicateWarning?: { detected: boolean; similar_tasks: { id: string; title: string; created_at: string; similarity_score: number }[] } | null; placementRecommendation?: any }) {
  const similarTask = payload.duplicateWarning?.detected ? payload.duplicateWarning.similar_tasks[0] : null

  if (similarTask) {
    showToast(
      t.value.suggestions.duplicateTaskWarning.replace('{title}', similarTask.title),
      `/tasks?task=${similarTask.id}`,
      t.value.suggestions.viewTask
    )
    return
  }

  // Show placement recommendation if available
  if (payload.placementRecommendation) {
    const placement = payload.placementRecommendation
    const startTime = new Date(placement.recommended_start_time).toLocaleTimeString(undefined, {
      hour: '2-digit',
      minute: '2-digit'
    })
    const message = `${t.value.common.taskCreated.replace('{title}', payload.title)} — ${placement.reason} (${startTime})`
    showToast(
      message,
      `/tasks?task=${payload.taskId}`,
      t.value.common.view
    )
    return
  }

  showToast(
    t.value.common.taskCreated.replace('{title}', payload.title),
    `/tasks?task=${payload.taskId}`,
    t.value.common.view
  )
}

function handleTaskAcceptFailed(payload: { candidateId: string; title: string; message: string }) {
  showToast(t.value.suggestions.taskAcceptFailed.replace('{title}', payload.title))
}

async function handleDismissTask(id: string) {
  await suggestionsStore.dismissTaskCandidate(id)
}

onMounted(async () => {
  // Try to fetch existing review for today
  try {
    await suggestionsStore.fetchDailyReview(selectedDate.value)
  } catch (e) {
    // If no review exists, that's fine - user can generate one
    console.log('No existing review for today')
  }
})
</script>
