import apiClient from './client';
import type {
  ExecutionExplanation,
  AdaptationCandidate,
  TaskCandidate,
  DailyReview,
  DailyReviewResponse,
  GenerateDailyReviewResponse
} from '../types/suggestion';

export class SuggestionsApi {
  static async generateDailyReview(
    date: string,
    language: string = 'ru'
  ): Promise<GenerateDailyReviewResponse> {
    const response = await apiClient.post(`/api/v1/suggestions/daily-review/${date}`, {
      language
    });
    return response.data;
  }

  static async getDailyReview(
    date: string
  ): Promise<DailyReviewResponse> {
    const response = await apiClient.get(`/api/v1/suggestions/daily-review/${date}`);
    return response.data;
  }

  static async updateAdaptationStatus(
    candidateId: string,
    status: 'pending' | 'accepted' | 'dismissed'
  ): Promise<{message: string}> {
    const response = await apiClient.patch(`/api/v1/suggestions/adaptation-candidates/${candidateId}/status`, {
      status
    });
    return response.data;
  }

  static async updateTaskCandidateStatus(
    candidateId: string,
    status: 'pending' | 'accepted' | 'dismissed'
  ): Promise<{message: string}> {
    const response = await apiClient.patch(`/api/v1/suggestions/task-candidates/${candidateId}/status`, {
      status
    });
    return response.data;
  }

  static async listAdaptationCandidates(
    reviewId: string,
    status?: 'pending' | 'accepted' | 'dismissed'
  ): Promise<AdaptationCandidate[]> {
    const params = new URLSearchParams();
    if (status) params.append('status', status);
    const response = await apiClient.get(`/api/v1/suggestions/reviews/${reviewId}/adaptation-candidates?${params}`);
    return response.data;
  }

  static async listTaskCandidates(
    reviewId: string,
    status?: 'pending' | 'accepted' | 'dismissed'
  ): Promise<TaskCandidate[]> {
    const params = new URLSearchParams();
    if (status) params.append('status', status);
    const response = await apiClient.get(`/api/v1/suggestions/reviews/${reviewId}/task-candidates?${params}`);
    return response.data;
  }
}
