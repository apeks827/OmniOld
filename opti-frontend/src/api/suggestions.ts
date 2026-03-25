import apiClient from './client'
import type {
  AdaptationCandidate,
  TaskCandidate,
  DailyReviewResponse,
  GenerateDailyReviewResponse,
  SuggestionStatus,
  TaskCandidateAcceptResponse,
  AdaptationCandidateAcceptResponse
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
    status: SuggestionStatus
  ): Promise<TaskCandidateAcceptResponse | { message: string }> {
    const response = await apiClient.patch(
      `/api/v1/suggestions/task-candidates/${candidateId}/status`,
      null,
      {
        params: { status }
      }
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
}
