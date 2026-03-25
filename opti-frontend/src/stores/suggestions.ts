import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { SuggestionsApi } from '../api/suggestions'
import type {
  ExecutionExplanation,
  AdaptationCandidate,
  TaskCandidate,
  DailyReview,
  DailyReviewResponse,
  GenerateDailyReviewResponse
} from '../types/suggestion'

export const useSuggestionsStore = defineStore('suggestions', () => {
  // State
  const dailyReview = ref<DailyReview | null>(null)
  const adaptationCandidates = ref<AdaptationCandidate[]>([])
  const taskCandidates = ref<TaskCandidate[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)
  const currentDate = ref<string>(new Date().toISOString().split('T')[0]) // YYYY-MM-DD

  // Getters
  const pendingAdaptationCandidates = computed(() => 
    adaptationCandidates.value.filter(c => c.status === 'pending')
  )

  const pendingTaskCandidates = computed(() => 
    taskCandidates.value.filter(c => c.status === 'pending')
  )

  const acceptedAdaptationCandidates = computed(() => 
    adaptationCandidates.value.filter(c => c.status === 'accepted')
  )

  const acceptedTaskCandidates = computed(() => 
    taskCandidates.value.filter(c => c.status === 'accepted')
  )

  // Actions
  async function fetchDailyReview(date?: string) {
    if (date) {
      currentDate.value = date
    }
    loading.value = true
    error.value = null
    try {
      const response = await SuggestionsApi.getDailyReview(currentDate.value)
      dailyReview.value = response.review
      adaptationCandidates.value = response.adaptation_candidates
      taskCandidates.value = response.task_candidates
    } catch (e: any) {
      error.value = e.message || 'Failed to fetch daily review'
      console.error(e)
    } finally {
      loading.value = false
    }
  }

  async function generateDailyReview(date?: string, language: string = 'ru') {
    if (date) {
      currentDate.value = date
    }
    loading.value = true
    error.value = null
    try {
      const response = await SuggestionsApi.generateDailyReview(currentDate.value, language)
      // Note: the generate endpoint does not return the review with ID, so we need to fetch it again
      // Alternatively, we can adjust the backend to return the review ID, but for now we fetch again
      await fetchDailyReview(currentDate.value)
    } catch (e: any) {
      error.value = e.message || 'Failed to generate daily review'
      console.error(e)
    } finally {
      loading.value = false
    }
  }

  async function acceptAdaptationCandidate(id: string) {
    loading.value = true
    error.value = null
    try {
      await SuggestionsApi.updateAdaptationStatus(id, 'accepted')
      // Update local state
      const index = adaptationCandidates.value.findIndex(c => c.id === id)
      if (index !== -1) {
        adaptationCandidates.value[index].status = 'accepted'
      }
    } catch (e: any) {
      error.value = e.message || 'Failed to accept adaptation candidate'
      console.error(e)
      throw e
    } finally {
      loading.value = false
    }
  }

  async function dismissAdaptationCandidate(id: string) {
    loading.value = true
    error.value = null
    try {
      await SuggestionsApi.updateAdaptationStatus(id, 'dismissed')
      // Update local state
      const index = adaptationCandidates.value.findIndex(c => c.id === id)
      if (index !== -1) {
        adaptationCandidates.value[index].status = 'dismissed'
      }
    } catch (e: any) {
      error.value = e.message || 'Failed to dismiss adaptation candidate'
      console.error(e)
      throw e
    } finally {
      loading.value = false
    }
  }

  async function acceptTaskCandidate(id: string) {
    loading.value = true
    error.value = null
    try {
      await SuggestionsApi.updateTaskCandidateStatus(id, 'accepted')
      // Update local state
      const index = taskCandidates.value.findIndex(c => c.id === id)
      if (index !== -1) {
        taskCandidates.value[index].status = 'accepted'
      }
    } catch (e: any) {
      error.value = e.message || 'Failed to accept task candidate'
      console.error(e)
      throw e
    } finally {
      loading.value = false
    }
  }

  async function dismissTaskCandidate(id: string) {
    loading.value = true
    error.value = null
    try {
      await SuggestionsApi.updateTaskCandidateStatus(id, 'dismissed')
      // Update local state
      const index = taskCandidates.value.findIndex(c => c.id === id)
      if (index !== -1) {
        taskCandidates.value[index].status = 'dismissed'
      }
    } catch (e: any) {
      error.value = e.message || 'Failed to dismiss task candidate'
      console.error(e)
      throw e
    } finally {
      loading.value = false
    }
  }

  // Initialize: fetch today's review on store creation
  // Note: we don't auto-fetch here to avoid slowing down app init; let the page call it on mount.
  // But we can call it if we want to have data ready.
  // We'll leave it to the page to call fetch or generate.

  return {
    // State
    dailyReview,
    adaptationCandidates,
    taskCandidates,
    loading,
    error,
    currentDate,
    // Getters
    pendingAdaptationCandidates,
    pendingTaskCandidates,
    acceptedAdaptationCandidates,
    acceptedTaskCandidates,
    // Actions
    fetchDailyReview,
    generateDailyReview,
    acceptAdaptationCandidate,
    dismissAdaptationCandidate,
    acceptTaskCandidate,
    dismissTaskCandidate
  }
})