import apiClient from './client'
import type {
  AdaptationCandidate,
  TaskCandidate,
  DailyReviewResponse,
  GenerateDailyReviewResponse,
  SuggestionStatus,
  TaskCandidateAcceptResponse,
  AdaptationCandidateAcceptResponse,
  GroupAcceptanceResponse,
  MaterializationOption
} from '../types/suggestion'

export class SuggestionsApi {
  static async generateDailyReview(
    date: string,
    language: string = 'ru'
  ): Promise<GenerateDailyReviewResponse> {
    const response = await apiClient.post(`/api/v1/suggestions/daily-review/${date}`, {
      language
    })
    return response.data
  }

  static async getDailyReview(date: string): Promise<DailyReviewResponse> {
    const response = await apiClient.get(`/api/v1/suggestions/daily-review/${date}`)
    return response.data
  }

  static async updateAdaptationStatus(
    candidateId: string,
    status: SuggestionStatus
  ): Promise<AdaptationCandidateAcceptResponse | { message: string }> {
    const response = await apiClient.patch(
      `/api/v1/suggestions/adaptation-candidates/${candidateId}/status`,
      null,
      {
        params: { status }
      }
    )
    return response.data
  }

  static async updateTaskCandidateStatus(
    candidateId: string,
    status: SuggestionStatus,
    options?: {
      materializationOption?: MaterializationOption
      attachToTaskId?: string
    }
  ): Promise<TaskCandidateAcceptResponse | { message: string }> {
    const params = new URLSearchParams()
    params.append('status', status)
    if (options?.materializationOption) {
      params.append('materialization_option', options.materializationOption)
    }
    if (options?.attachToTaskId) {
      params.append('attach_to_task_id', options.attachToTaskId)
    }
    const response = await apiClient.patch(
      `/api/v1/suggestions/task-candidates/${candidateId}/status?${params}`,
      null
    )
    return response.data
  }

  static async listAdaptationCandidates(
    reviewId: string,
    status?: SuggestionStatus
  ): Promise<AdaptationCandidate[]> {
    const params = new URLSearchParams()
    if (status) params.append('status', status)
    const response = await apiClient.get(`/api/v1/suggestions/reviews/${reviewId}/adaptation-candidates?${params}`)
    return response.data
  }

  static async listTaskCandidates(
    reviewId: string,
    status?: SuggestionStatus
  ): Promise<TaskCandidate[]> {
    const params = new URLSearchParams()
    if (status) params.append('status', status)
    const response = await apiClient.get(`/api/v1/suggestions/reviews/${reviewId}/task-candidates?${params}`)
    return response.data
  }

  static async acceptTaskCandidateGroup(
    groupId: string,
    options?: {
      materializationOption?: MaterializationOption
      attachToTaskId?: string
    }
  ): Promise<GroupAcceptanceResponse> {
    const params = new URLSearchParams()
    if (options?.materializationOption) {
      params.append('materialization_option', options.materializationOption)
    }
    if (options?.attachToTaskId) {
      params.append('attach_to_task_id', options.attachToTaskId)
    }
    const response = await apiClient.post(
      `/api/v1/suggestions/task-candidate-groups/${groupId}/accept?${params}`,
      null
    )
    return response.data
  }
}
