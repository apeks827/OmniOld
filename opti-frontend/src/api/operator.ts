import apiClient, { toApiError } from '@/api/client'
import type { ApiError } from '@/types/api'

export type OperatorSurface = 'web' | 'telegram'
export type OperatorActionName =
  | 'task.complete'
  | 'inbox.discard'
  | 'suggestion.task_candidate.set_status'
  | 'suggestion.adaptation_candidate.set_status'
export type OperatorTargetType = 'task' | 'inbox_item' | 'task_candidate' | 'adaptation_candidate'
export type OperatorActionStatus = 'applied' | 'noop'

export interface OperatorCaptureResponse {
  inbox_item_id: string
  status: string
  source: string
  accepted: boolean
  duplicate_of: string | null
}

export interface OperatorInboxItem {
  id: string
  text: string
  status: string
  source: string
  created_at: string
}

export interface OperatorTaskItem {
  id: string
  title: string
  status: string
  priority: string
  due_date: string | null
}

export interface OperatorCalendarItem {
  id: string
  title: string
  start_time: string
  end_time: string
  all_day: boolean
  source: string
}

export interface OperatorDailyReviewSummary {
  exists: boolean
  review_id: string | null
  pending_suggestions_count: number
}

export interface OperatorNotificationStatus {
  has_notification: boolean
  id: string | null
  type: string | null
  status: 'pending' | 'delivered' | 'failed' | null
  created_at: string | null
  delivered_at: string | null
  error_message: string | null
}

export interface OperatorTodayResponse {
  date: string
  tasks: OperatorTaskItem[]
  calendar: OperatorCalendarItem[]
  inbox_count: number
  daily_review: OperatorDailyReviewSummary
  notification_status: OperatorNotificationStatus
}

export interface OperatorInboxResponse {
  items: OperatorInboxItem[]
  total: number
  limit: number
  offset: number
}

export interface OperatorActionRequest {
  action: OperatorActionName
  target_type: OperatorTargetType
  target_id: string
  payload?: Record<string, unknown>
}

export interface OperatorActionResult {
  status: OperatorActionStatus
  action: OperatorActionName
  target_type: OperatorTargetType
  target_id: string
  detail: string | null
  entity_type: string | null
  entity_id: string | null
  applied_result?: Record<string, unknown> | null
}

export interface OperatorActionResponse {
  ok: boolean
  result: OperatorActionResult
}

export const operatorApi = {
  async capture(
    text: string,
    surface: OperatorSurface = 'web'
  ): Promise<{ data: OperatorCaptureResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<OperatorCaptureResponse>('/api/v1/operator/capture', {
        text,
        surface
      })
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },

  async getToday(date?: string): Promise<{ data: OperatorTodayResponse | null; error: ApiError | null }> {
    try {
      const params = new URLSearchParams()
      if (date) {
        params.append('date', date)
      }
      const query = params.toString()
      const response = await apiClient.get<OperatorTodayResponse>(`/api/v1/operator/today${query ? `?${query}` : ''}`)
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },

  async getInbox(
    limit = 50,
    offset = 0
  ): Promise<{ data: OperatorInboxResponse | null; error: ApiError | null }> {
    try {
      const params = new URLSearchParams({
        limit: String(limit),
        offset: String(offset)
      })
      const response = await apiClient.get<OperatorInboxResponse>(`/api/v1/operator/inbox?${params.toString()}`)
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },

  async act(
    request: OperatorActionRequest
  ): Promise<{ data: OperatorActionResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<OperatorActionResponse>('/api/v1/operator/actions', request)
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  }
}
