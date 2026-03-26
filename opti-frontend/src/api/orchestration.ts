import type { ApiError } from '@/types/api'
import type {
  OrchestrationRunDetailResponse,
  OrchestrationRunListResponse,
  OrchestrationStatusResponse,
  OrchestrationRunStatsResponse,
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
    start_date?: string
    end_date?: string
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

  async getStats(params: {
    days_back?: number
  } = {}): Promise<{ data: OrchestrationRunStatsResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.get<OrchestrationRunStatsResponse>('/api/v1/orchestration/runs/stats', {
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

  async retryRun(runId: string): Promise<{ data: any | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post(`/api/v1/orchestration/runs/${runId}/retry`, {})
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },
}
