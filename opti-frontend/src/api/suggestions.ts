import apiClient from './client';
import type {
  Suggestion,
  SuggestionCreate,
  SuggestionUpdate,
  SuggestionListResponse
} from '../types/suggestion';

export class SuggestionsApi {
  static async listSuggestions(
    status?: string,
    type?: string,
    limit: number = 100,
    offset: number = 0
  ): Promise<SuggestionListResponse> {
    const params = new URLSearchParams();
    if (status) params.append('status', status);
    if (type) params.append('type', type);
    params.append('limit', limit.toString());
    params.append('offset', offset.toString());
    
    const response = await apiClient.get(`/api/v1/suggestions?${params}`);
    return response.data;
  }

  static async getSuggestion(id: string): Promise<Suggestion> {
    const response = await apiClient.get(`/api/v1/suggestions/${id}`);
    return response.data;
  }

  static async createSuggestion(data: SuggestionCreate): Promise<Suggestion> {
    const response = await apiClient.post('/api/v1/suggestions', data);
    return response.data;
  }

  static async updateSuggestion(id: string, data: SuggestionUpdate): Promise<Suggestion> {
    const response = await apiClient.patch(`/api/v1/suggestions/${id}`, data);
    return response.data;
  }

  static async acceptSuggestion(id: string): Promise<Suggestion> {
    const response = await apiClient.post(`/api/v1/suggestions/${id}/accept`);
    return response.data;
  }

  static async rejectSuggestion(id: string): Promise<Suggestion> {
    const response = await apiClient.post(`/api/v1/suggestions/${id}/reject`);
    return response.data;
  }

  static async deleteSuggestion(id: string): Promise<void> {
    await apiClient.delete(`/api/v1/suggestions/${id}`);
  }
}
