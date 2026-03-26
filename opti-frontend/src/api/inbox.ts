import type { ApiError } from '@/types/api';
import type {
  BulkDeleteResponse,
  BulkMaterializeResponse,
  BulkEnrichResponse,
} from '@/types/inbox';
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
  async enrichItem(id: string): Promise<{ data: any | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post(`/api/v1/inbox/${id}/enrich`);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Force re-enrich an inbox item
   */
  async forceEnrichItem(id: string): Promise<{ data: any | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post(`/api/v1/inbox/${id}/force-enrich`);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Materialize an inbox item into a task
   */
  async materializeItem(id: string, overrides: any = {}): Promise<{ data: { task_id: string } | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<{ task_id: string }>(`/api/v1/inbox/${id}/materialize`, overrides);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Discard an inbox item
   */
  async discardItem(id: string): Promise<{ data: any | null; error: ApiError | null }> {
    try {
      const response = await apiClient.patch(`/api/v1/inbox/${id}/discard`);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Bulk delete inbox items
   */
  async bulkDelete(item_ids: string[]): Promise<{ data: BulkDeleteResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<BulkDeleteResponse>('/api/v1/inbox/bulk/delete', { item_ids });
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Bulk materialize inbox items
   */
  async bulkMaterialize(item_ids: string[]): Promise<{ data: BulkMaterializeResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<BulkMaterializeResponse>('/api/v1/inbox/bulk/materialize', { item_ids });
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Bulk enrich inbox items
   */
  async bulkEnrich(item_ids: string[]): Promise<{ data: BulkEnrichResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<BulkEnrichResponse>('/api/v1/inbox/bulk/enrich', { item_ids });
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Force bulk re-enrich inbox items
   */
  async forceBulkEnrich(item_ids: string[]): Promise<{ data: BulkEnrichResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<BulkEnrichResponse>('/api/v1/inbox/bulk/force-enrich', { item_ids });
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  }
};