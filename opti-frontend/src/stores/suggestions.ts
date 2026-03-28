import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getLocalDateString } from '@/utils/date'
import { SuggestionsApi } from '../api/suggestions'
import { toApiError } from '../api/client'
import type {
  AdaptationCandidate,
  TaskCandidate,
  DailyReview,
  TaskCandidateAcceptResponse,
  AdaptationCandidateAcceptResponse,
  GroupAcceptanceResponse,
  DuplicateWarning,
  TaskCandidateGroup,
  MaterializationOption,
  AttachmentOpportunity,
  DayContextWarning
} from '../types/suggestion'

export const useSuggestionsStore = defineStore('suggestions', () => {
  const dailyReview = ref<DailyReview | null>(null)
  const adaptationCandidates = ref<AdaptationCandidate[]>([])
  const taskCandidates = ref<TaskCandidate[]>([])
  const taskCandidateGroups = ref<TaskCandidateGroup[]>([])
  const taskCandidateErrors = ref<Record<string, string>>({})
  const loading = ref(false)
  const error = ref<string | null>(null)
  const reviewMissing = ref(false)
  const currentDate = ref<string>(getLocalDateString())

  const suggestionState = computed<'missing' | 'stale' | 'empty' | 'processed' | 'pending'>(() => {
    if (reviewMissing.value || !dailyReview.value) return 'missing'

    const pendingCount = pendingAdaptationCandidates.value.length + pendingTaskCandidates.value.length
    if (pendingCount > 0) return 'pending'

    const totalCount = adaptationCandidates.value.length + taskCandidates.value.length
    if (totalCount === 0) return 'empty'

    const generatedAt = dailyReview.value.last_suggestions_generated_at
    if (!generatedAt) return 'stale'

    const generated = new Date(generatedAt)
    const hoursSince = (Date.now() - generated.getTime()) / (1000 * 60 * 60)
    if (hoursSince > 24) return 'stale'

    return 'processed'
  })

  const suggestionsLastGeneratedAt = computed(() => dailyReview.value?.last_suggestions_generated_at ?? null)

  const hasProcessedSuggestions = computed(() => {
    const totalCount = adaptationCandidates.value.length + taskCandidates.value.length
    const pendingCount = pendingAdaptationCandidates.value.length + pendingTaskCandidates.value.length
    return totalCount > 0 && pendingCount === 0
  })

  const pendingAdaptationCandidates = computed(() =>
    adaptationCandidates.value.filter((candidate) => candidate.status === 'pending')
  )

  const pendingTaskCandidates = computed(() =>
    taskCandidates.value.filter((candidate) => candidate.status === 'pending')
  )

  const acceptedAdaptationCandidates = computed(() =>
    adaptationCandidates.value.filter((candidate) => candidate.status === 'accepted')
  )

  const acceptedTaskCandidates = computed(() =>
    taskCandidates.value.filter((candidate) => candidate.status === 'accepted')
  )

  async function fetchDailyReview(date?: string) {
    if (date) {
      currentDate.value = date
    }

    loading.value = true
    error.value = null
    reviewMissing.value = false

    try {
      const response = await SuggestionsApi.getDailyReview(currentDate.value)
      dailyReview.value = response.review
      adaptationCandidates.value = response.adaptation_candidates
      taskCandidates.value = response.task_candidates
      taskCandidateGroups.value = response.task_candidate_groups ?? []
    } catch (e: unknown) {
      const apiError = toApiError(e)
      const status = apiError.details?.status

      dailyReview.value = null
      adaptationCandidates.value = []
      taskCandidates.value = []
      taskCandidateGroups.value = []

      if (status === 404) {
        reviewMissing.value = true
        return
      }

      error.value = apiError.message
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
    reviewMissing.value = false

    try {
      await SuggestionsApi.generateDailyReview(currentDate.value, language)
      await fetchDailyReview(currentDate.value)
    } catch (e: unknown) {
      const apiError = toApiError(e)
      error.value = apiError.message
      console.error(e)
    } finally {
      loading.value = false
    }
  }

  async function acceptAdaptationCandidate(id: string): Promise<{ appliedEntityType: string; appliedEntityId: string } | null> {
    loading.value = true
    error.value = null

    try {
      const response = await SuggestionsApi.updateAdaptationStatus(id, 'accepted')

      if ('applied_entity_id' in response) {
        const acceptResponse = response as AdaptationCandidateAcceptResponse
        const index = adaptationCandidates.value.findIndex((candidate) => candidate.id === id)
        if (index !== -1) {
          adaptationCandidates.value[index] = acceptResponse.candidate
        }

        return {
          appliedEntityType: acceptResponse.applied_entity_type,
          appliedEntityId: acceptResponse.applied_entity_id
        }
      }

      const index = adaptationCandidates.value.findIndex((candidate) => candidate.id === id)
      if (index !== -1) {
        adaptationCandidates.value[index].status = 'accepted'
      }

      return null
    } catch (e: unknown) {
      const apiError = toApiError(e)
      error.value = apiError.message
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
      const index = adaptationCandidates.value.findIndex((candidate) => candidate.id === id)
      if (index !== -1) {
        adaptationCandidates.value[index].status = 'dismissed'
      }
    } catch (e: unknown) {
      const apiError = toApiError(e)
      error.value = apiError.message
      console.error(e)
      throw e
    } finally {
      loading.value = false
    }
  }

  async function acceptTaskCandidate(
    id: string,
    options?: {
      materializationOption?: MaterializationOption
      attachToTaskId?: string
    }
  ): Promise<{
    taskId: string
    duplicateWarning?: DuplicateWarning | null
    placementRecommendation?: TaskCandidate['placement_json']
    materializationOption?: MaterializationOption
    recommendedOption?: MaterializationOption | null
    attachmentOpportunities?: AttachmentOpportunity[]
    dayContextWarning?: DayContextWarning | null
    candidate: TaskCandidate
  } | null> {
    loading.value = true
    error.value = null

    try {
      const response = await SuggestionsApi.updateTaskCandidateStatus(id, 'accepted', {
        materializationOption: options?.materializationOption,
        attachToTaskId: options?.attachToTaskId
      })

      if ('task_id' in response) {
        const acceptResponse = response as TaskCandidateAcceptResponse
        const index = taskCandidates.value.findIndex((candidate) => candidate.id === id)
        if (index !== -1) {
          taskCandidates.value[index] = acceptResponse.candidate
        }
        return {
          taskId: acceptResponse.task_id,
          duplicateWarning: acceptResponse.duplicate_warning ?? null,
          placementRecommendation: acceptResponse.candidate.placement_json ?? null,
          materializationOption: acceptResponse.materialization_option,
          recommendedOption: acceptResponse.recommended_option ?? null,
          attachmentOpportunities: acceptResponse.attachment_opportunities ?? [],
          dayContextWarning: acceptResponse.day_context_warning ?? null,
          candidate: acceptResponse.candidate,
        }
      }

      return null
    } catch (e: unknown) {
      const apiError = toApiError(e)
      error.value = apiError.message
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
      const index = taskCandidates.value.findIndex((candidate) => candidate.id === id)
      if (index !== -1) {
        taskCandidates.value[index].status = 'dismissed'
      }
    } catch (e: unknown) {
      const apiError = toApiError(e)
      error.value = apiError.message
      console.error(e)
      throw e
    } finally {
      loading.value = false
    }
  }

  async function acceptTaskCandidateGroup(
    groupId: string,
    options?: {
      materializationOption?: MaterializationOption
      attachToTaskId?: string
    }
  ): Promise<GroupAcceptanceResponse | null> {
    loading.value = true
    error.value = null

    try {
      const response = await SuggestionsApi.acceptTaskCandidateGroup(groupId, {
        materializationOption: options?.materializationOption,
        attachToTaskId: options?.attachToTaskId,
      })

      // Remove accepted candidates from the list
      for (const acceptedItem of response.accepted) {
        const index = taskCandidates.value.findIndex((c) => c.id === acceptedItem.candidate_id)
        if (index !== -1) {
          taskCandidates.value.splice(index, 1)
        }
      }

      // Store failure reasons for remaining candidates
      for (const failedItem of response.failures) {
        taskCandidateErrors.value[failedItem.candidate_id] = failedItem.reason
      }

      // Update groups to reflect new pending count
      const groupIndex = taskCandidateGroups.value.findIndex((g) => g.group_id === groupId)
      if (groupIndex !== -1) {
        const remainingCandidateIds = taskCandidateGroups.value[groupIndex].candidate_ids.filter(
          (candidateId) => !response.accepted.some((item) => item.candidate_id === candidateId)
        )
        if (remainingCandidateIds.length === 0) {
          taskCandidateGroups.value.splice(groupIndex, 1)
        } else {
          taskCandidateGroups.value[groupIndex].candidate_ids = remainingCandidateIds
        }
      }

      return response
    } catch (e: unknown) {
      const apiError = toApiError(e)
      error.value = apiError.message
      console.error(e)
      throw e
    } finally {
      loading.value = false
    }
  }

  return {
    dailyReview,
    adaptationCandidates,
    taskCandidates,
    taskCandidateGroups,
    taskCandidateErrors,
    loading,
    error,
    reviewMissing,
    currentDate,
    suggestionState,
    suggestionsLastGeneratedAt,
    hasProcessedSuggestions,
    pendingAdaptationCandidates,
    pendingTaskCandidates,
    acceptedAdaptationCandidates,
    acceptedTaskCandidates,
    fetchDailyReview,
    generateDailyReview,
    acceptAdaptationCandidate,
    dismissAdaptationCandidate,
    acceptTaskCandidate,
    dismissTaskCandidate,
    acceptTaskCandidateGroup
  }
})
