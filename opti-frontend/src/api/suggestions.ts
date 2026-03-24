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
    
    const response = await apiClient.get(`/suggestions?${params}`);
    return response.data;
  }

  static async getSuggestion(id: string): Promise<Suggestion> {
    const response = await apiClient.get(`/suggestions/${id}`);
    return response.data;
  }

  static async createSuggestion(data: SuggestionCreate): Promise<Suggestion> {
    const response = await apiClient.post('/suggestions', data);
    return response.data;
  }

  static async updateSuggestion(id: string, data: SuggestionUpdate): Promise<Suggestion> {
    const response = await apiClient.patch(`/suggestions/${id}`, data);
    return response.data;
  }

  static async acceptSuggestion(id: string): Promise<Suggestion> {
    const response = await apiClient.post(`/suggestions/${id}/accept`);
    return response.data;
  }

  static async rejectSuggestion(id: string): Promise<Suggestion> {
    const response = await apiClient.post(`/suggestions/${id}/reject`);
    return response.data;
  }

  static async deleteSuggestion(id: string): Promise<void> {
    await apiClient.delete(`/suggestions/${id}`);
  }
}
