import type { ApiError } from '@/types/api';
import apiClient, { toApiError } from '@/api/client';

/**
 * Typed inbox API client
 */
export const inboxApi = {
  /**
   * Capture a task from text input
   */
  async captureTask(text: string): Promise<{ data: { id: string } | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<{ id: string }>('/api/v1/inbox/capture', { text });
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Enrich an inbox item
   */
  async enrichItem(id: string): Promise<{ data: null; error: ApiError | null }> {
    try {
      await apiClient.post(`/api/v1/inbox/${id}/enrich`);
      return { data: null, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Materialize an inbox item into a task
   */
  async materializeItem(id: string): Promise<{ data: null; error: ApiError | null }> {
    try {
      await apiClient.post(`/api/v1/inbox/${id}/materialize`);
      return { data: null, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  }
};