<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <div class="px-6 py-4 border-b">
      <div class="flex items-center justify-between">
        <h2 class="text-lg font-medium text-gray-900">{{ t.suggestions.title }}</h2>
        <router-link
          to="/suggestions"
          class="text-sm text-blue-600 hover:text-blue-700 font-medium"
        >
          {{ t.common.viewAll }} →
        </router-link>
      </div>
    </div>

    <div v-if="loading" class="px-6 py-8 flex flex-col items-center justify-center text-gray-500">
      <div class="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600 mb-2"></div>
      <p class="text-sm">{{ t.suggestions.loading }}</p>
    </div>

    <div v-else-if="error" class="px-6 py-6">
      <div class="bg-red-50 border border-red-200 rounded-lg p-4 text-center">
        <p class="text-red-700 text-sm">{{ error }}</p>
        <button
          @click="handleRetry"
          class="mt-2 px-3 py-1 bg-red-100 text-red-700 text-xs font-medium rounded hover:bg-red-200 transition-colors"
        >
          {{ t.common.tryAgain }}
        </button>
      </div>
    </div>

    <div v-else-if="suggestionState === 'missing'" class="px-6 py-8 text-center">
      <div class="bg-gray-50 rounded-full p-3 mb-3 mx-auto w-12 h-12 flex items-center justify-center">
        <svg class="w-6 h-6 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
        </svg>
      </div>
      <h3 class="text-sm font-medium text-gray-900 mb-1">{{ t.suggestions.noReview }}</h3>
      <p class="text-xs text-gray-500 max-w-xs mx-auto mb-3">
        {{ t.orchestration.scheduledAt.replace('{time}', '06:00') }}
      </p>
      <router-link
        to="/suggestions"
        class="inline-flex items-center px-3 py-1.5 text-xs font-medium text-blue-600 hover:text-blue-700"
      >
        {{ t.suggestions.generateButton }}
      </router-link>
    </div>

    <div v-else-if="suggestionState === 'empty'" class="px-6 py-8 text-center">
      <div class="bg-green-50 rounded-full p-3 mb-3 mx-auto w-12 h-12 flex items-center justify-center">
        <svg class="w-6 h-6 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
        </svg>
      </div>
      <h3 class="text-sm font-medium text-gray-900 mb-1">{{ t.suggestions.noCandidates }}</h3>
      <p class="text-xs text-gray-500 max-w-xs mx-auto mb-2">
        {{ t.suggestions.subtitle }}
      </p>
      <p v-if="generatedAtText" class="text-xs text-gray-400">
        {{ generatedAtText }}
      </p>
    </div>

    <div v-else-if="suggestionState === 'processed'" class="px-6 py-8 text-center">
      <div class="bg-blue-50 rounded-full p-3 mb-3 mx-auto w-12 h-12 flex items-center justify-center">
        <svg class="w-6 h-6 text-blue-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
      </div>
      <h3 class="text-sm font-medium text-gray-900 mb-1">{{ t.suggestions.accepted }}</h3>
      <p class="text-xs text-gray-500 max-w-xs mx-auto mb-2">
        {{ processedCount }} {{ processedCount === 1 ? 'suggestion' : 'suggestions' }} processed
      </p>
      <p v-if="generatedAtText" class="text-xs text-gray-400">
        {{ generatedAtText }}
      </p>
    </div>

    <div v-else-if="suggestionState === 'stale'" class="px-6 py-8 text-center">
      <div class="bg-yellow-50 rounded-full p-3 mb-3 mx-auto w-12 h-12 flex items-center justify-center">
        <svg class="w-6 h-6 text-yellow-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
      </div>
      <h3 class="text-sm font-medium text-gray-900 mb-1">Suggestions may be outdated</h3>
      <p v-if="generatedAtText" class="text-xs text-gray-400">
        {{ generatedAtText }}
      </p>
    </div>

    <div v-else class="divide-y">
      <div
        v-for="candidate in displayedAdaptationCandidates"
        :key="candidate.id"
        class="px-6 py-4"
      >
        <div class="flex items-start justify-between gap-4">
          <div class="flex-1 min-w-0">
            <h3 class="text-sm font-medium text-gray-900 mb-1 truncate">
              {{ candidate.proposed_change }}
            </h3>
            <p class="text-xs text-gray-600 mb-2 line-clamp-2">
              {{ candidate.reason_summary }}
            </p>
            <div class="flex items-center gap-2 flex-wrap">
              <span
                class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium"
                :class="getKindBadgeClass(candidate.candidate_kind)"
              >
                {{ t.suggestions.candidateKinds[candidate.candidate_kind] }}
              </span>
              <router-link
                v-if="candidate.applied_entity_type === 'calendar_slot' && candidate.applied_entity_id"
                :to="`/calendar?slot=${candidate.applied_entity_id}`"
                class="inline-flex items-center text-xs text-blue-600 hover:text-blue-700"
              >
                {{ t.suggestions.viewCalendarSlot }}
              </router-link>
            </div>
          </div>
          <div class="flex gap-1 shrink-0">
            <div v-if="!candidate.can_accept" class="flex items-center">
              <span
                class="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-gray-100 text-gray-600"
                :title="t.suggestions.cannotAcceptHint"
              >
                {{ t.suggestions.cannotAccept }}
              </span>
            </div>
            <button
              v-if="candidate.can_accept"
              @click="handleAcceptAdaptation(candidate.id)"
              :disabled="actionLoading"
              class="inline-flex items-center p-1.5 border border-transparent text-xs font-medium rounded text-green-600 hover:bg-green-50 focus:outline-none disabled:opacity-50"
              :title="t.suggestions.accept"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
              </svg>
            </button>
            <button
              @click="handleDismissAdaptation(candidate.id)"
              :disabled="actionLoading"
              class="inline-flex items-center p-1.5 border border-gray-300 text-xs font-medium rounded text-gray-500 hover:bg-gray-50 focus:outline-none disabled:opacity-50"
              :title="t.suggestions.dismiss"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
      </div>

      <div
        v-for="candidate in displayedTaskCandidates"
        :key="candidate.id"
        class="px-6 py-4"
      >
        <div class="flex items-start justify-between gap-4">
          <div class="flex-1 min-w-0">
            <h3 class="text-sm font-medium text-gray-900 mb-1 truncate">
              {{ candidate.text }}
            </h3>
            <p class="text-xs text-gray-600 mb-2 line-clamp-2">
              {{ candidate.reason_summary }}
            </p>
            <div class="flex items-center gap-2">
              <span
                class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium"
                :class="getPriorityBadgeClass(candidate.priority)"
              >
                {{ t.suggestions.priority[candidate.priority] }}
              </span>
              <router-link
                v-if="candidate.materialized_task_id"
                :to="`/tasks?task=${candidate.materialized_task_id}`"
                class="inline-flex items-center text-xs text-blue-600 hover:text-blue-700"
              >
                {{ t.suggestions.viewTask }}
              </router-link>
            </div>
          </div>
          <div class="flex gap-1 shrink-0">
            <button
              @click="handleAcceptTask(candidate.id)"
              :disabled="actionLoading"
              class="inline-flex items-center p-1.5 border border-transparent text-xs font-medium rounded text-green-600 hover:bg-green-50 focus:outline-none disabled:opacity-50"
              :title="t.suggestions.accept"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
              </svg>
            </button>
            <button
              @click="handleDismissTask(candidate.id)"
              :disabled="actionLoading"
              class="inline-flex items-center p-1.5 border border-gray-300 text-xs font-medium rounded text-gray-500 hover:bg-gray-50 focus:outline-none disabled:opacity-50"
              :title="t.suggestions.dismiss"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useSuggestionsStore } from '@/stores/suggestions'
import { useLanguage } from '@/composables/useLanguage'
import type { CandidateKind, TaskPriority } from '@/types/suggestion'

const router = useRouter()
const suggestionsStore = useSuggestionsStore()
const { t, currentLanguage } = useLanguage()

const loading = ref(false)
const error = ref<string | null>(null)
const actionLoading = ref(false)

const MAX_DISPLAY = 3

const suggestionState = computed(() => suggestionsStore.suggestionState)

const displayedAdaptationCandidates = computed(() =>
  suggestionsStore.pendingAdaptationCandidates.slice(0, MAX_DISPLAY)
)

const displayedTaskCandidates = computed(() => {
  const remaining = MAX_DISPLAY - displayedAdaptationCandidates.value.length
  return remaining > 0 ? suggestionsStore.pendingTaskCandidates.slice(0, remaining) : []
})

const totalPendingCount = computed(() =>
  suggestionsStore.pendingAdaptationCandidates.length + suggestionsStore.pendingTaskCandidates.length
)

const processedCount = computed(() =>
  suggestionsStore.acceptedAdaptationCandidates.length + suggestionsStore.acceptedTaskCandidates.length
)

const generatedAtText = computed(() => {
  const timestamp = suggestionsStore.suggestionsLastGeneratedAt
  if (!timestamp) return null

  const generated = new Date(timestamp)
  const now = new Date()
  const diffMs = now.getTime() - generated.getTime()
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
  const diffMinutes = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60))

  // Check if this was actually generated by orchestration
  const isOrchestrationLinked = suggestionsStore.dailyReview?.orchestration_run_id != null

  if (currentLanguage.value === 'ru') {
    if (diffHours < 1) {
      if (diffMinutes < 5) {
        return isOrchestrationLinked ? 'Только что обновлено оркестрацией' : 'Только что обновлено'
      }
      return `Обновлено ${diffMinutes} мин назад`
    }
    if (diffHours < 24) {
      return `Обновлено ${diffHours} ч назад`
    }
    return `Последнее обновление ${generated.toLocaleDateString('ru-RU')}`
  }

  if (diffHours < 1) {
    if (diffMinutes < 5) {
      return isOrchestrationLinked ? 'Just refreshed by orchestration' : 'Just refreshed'
    }
    return `Refreshed ${diffMinutes} min ago`
  }
  if (diffHours < 24) {
    return `Refreshed ${diffHours}h ago`
  }
  return `Last refreshed ${generated.toLocaleDateString('en-US')}`
})

const getKindBadgeClass = (kind: CandidateKind): string => {
  const classes: Record<CandidateKind, string> = {
    reduce_scope: 'bg-blue-100 text-blue-800',
    schedule_buffer: 'bg-purple-100 text-purple-800',
    increase_energy: 'bg-green-100 text-green-800',
    delegate_task: 'bg-yellow-100 text-yellow-800',
    create_min_viable_version: 'bg-indigo-100 text-indigo-800',
    task_to_calendar: 'bg-cyan-100 text-cyan-800'
  }
  return classes[kind]
}

const getPriorityBadgeClass = (priority: TaskPriority): string => {
  const classes: Record<TaskPriority, string> = {
    low: 'bg-gray-100 text-gray-800',
    medium: 'bg-green-100 text-green-800',
    high: 'bg-orange-100 text-orange-800'
  }
  return classes[priority]
}

const loadSuggestions = async () => {
  loading.value = true
  error.value = null

  try {
    const today = new Date().toISOString().split('T')[0]
    await suggestionsStore.fetchDailyReview(today)
    error.value = suggestionsStore.error
  } finally {
    loading.value = false
  }
}

const handleRetry = async () => {
  await loadSuggestions()
}

const handleAcceptAdaptation = async (id: string) => {
  if (actionLoading.value) return
  actionLoading.value = true
  error.value = null

  try {
    const result = await suggestionsStore.acceptAdaptationCandidate(id)
    if (result?.appliedEntityType === 'calendar_slot') {
      router.push(`/calendar?slot=${result.appliedEntityId}`)
    }
  } catch {
    error.value = suggestionsStore.error ?? t.value.common.errorOccurred
  } finally {
    actionLoading.value = false
  }
}

const handleDismissAdaptation = async (id: string) => {
  if (actionLoading.value) return
  actionLoading.value = true
  error.value = null

  try {
    await suggestionsStore.dismissAdaptationCandidate(id)
  } catch {
    error.value = suggestionsStore.error ?? t.value.common.errorOccurred
  } finally {
    actionLoading.value = false
  }
}

const handleAcceptTask = async (id: string) => {
  if (actionLoading.value) return
  actionLoading.value = true
  error.value = null

  try {
    const taskId = await suggestionsStore.acceptTaskCandidate(id)
    if (taskId) {
      router.push(`/tasks?task=${taskId}`)
    }
  } catch {
    error.value = suggestionsStore.error ?? t.value.common.errorOccurred
  } finally {
    actionLoading.value = false
  }
}

const handleDismissTask = async (id: string) => {
  if (actionLoading.value) return
  actionLoading.value = true
  error.value = null

  try {
    await suggestionsStore.dismissTaskCandidate(id)
  } catch {
    error.value = suggestionsStore.error ?? t.value.common.errorOccurred
  } finally {
    actionLoading.value = false
  }
}

let refreshInterval: number | null = null

onMounted(() => {
  loadSuggestions()
  
  // Refresh every 5 minutes
  refreshInterval = window.setInterval(() => {
    loadSuggestions()
  }, 5 * 60 * 1000)
})

onUnmounted(() => {
  if (refreshInterval) {
    clearInterval(refreshInterval)
  }
})
</script>

<style scoped>
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
