import type { ApiError } from '@/types/api'
import type {
  OrchestrationRunDetailResponse,
  OrchestrationRunListResponse,
  OrchestrationStatusResponse,
} from '@/types/orchestration'
import apiClient, { toApiError } from '@/api/client'

export const orchestrationApi = {
  async getStatus(): Promise<{ data: OrchestrationStatusResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.get<OrchestrationStatusResponse>('/api/v1/orchestration/status')
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },

  async getRuns(params: {
    limit?: number
    offset?: number
    status?: string
  } = {}): Promise<{ data: OrchestrationRunListResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.get<OrchestrationRunListResponse>('/api/v1/orchestration/runs', {
        params,
      })
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },

  async getRun(runId: string): Promise<{ data: OrchestrationRunDetailResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.get<OrchestrationRunDetailResponse>(`/api/v1/orchestration/runs/${runId}`)
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },
}
