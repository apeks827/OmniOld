import type { ApiError } from '@/types/api'
import type { Setting, SettingsListResponse, SettingUpdate } from '@/types/settings'
import apiClient, { toApiError } from '@/api/client'

/**
 * Typed settings API client
 */
export const settingsApi = {
  /**
   * Get all settings
   */
  async getSettings(): Promise<{ data: SettingsListResponse | null; error: ApiError | null }> {
    try {
      const response = await apiClient.get<SettingsListResponse>('/api/v1/settings')
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },

  /**
   * Get a specific setting by key
   */
  async getSetting(key: string): Promise<{ data: Setting | null; error: ApiError | null }> {
    try {
      const response = await apiClient.get<Setting>(`/api/v1/settings/${key}`)
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },

  /**
   * Update a setting
   */
  async updateSetting(key: string, data: SettingUpdate): Promise<{ data: Setting | null; error: ApiError | null }> {
    try {
      const response = await apiClient.patch<Setting>(`/api/v1/settings/${key}`, data)
      return { data: response.data, error: null }
    } catch (error) {
      return { data: null, error: toApiError(error) }
    }
  },

  /**
   * Delete a setting
   */
  async deleteSetting(key: string): Promise<{ success: boolean; error: ApiError | null }> {
    try {
      await apiClient.delete(`/api/v1/settings/${key}`)
      return { success: true, error: null }
    } catch (error) {
      return { success: false, error: toApiError(error) }
    }
  }
}