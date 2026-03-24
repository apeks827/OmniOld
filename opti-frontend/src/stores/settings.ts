import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { settingsApi } from '@/api/settings'
import type { Setting, SettingUpdate } from '@/types/settings'
import type { ApiError } from '@/types/api'

export const useSettingsStore = defineStore('settings', () => {
  // State
  const loading = ref(false)
  const error = ref<ApiError | null>(null)
  const settings = ref<Setting[]>([])
  const total = ref(0)

  // Computed
  const settingsMap = computed(() => {
    const map: Record<string, string> = {}
    settings.value.forEach(setting => {
      map[setting.key] = setting.value
    })
    return map
  })

  const hasSettings = computed(() => settings.value.length > 0)

  // Actions
  const fetchSettings = async () => {
    loading.value = true
    error.value = null

    try {
      const { data, error: apiError } = await settingsApi.getSettings()
      
      if (apiError) {
        error.value = apiError
        return
      }
      
      if (data) {
        settings.value = data.settings
        total.value = data.total
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to fetch settings',
        details: {}
      }
    } finally {
      loading.value = false
    }
  }

  const fetchSetting = async (key: string) => {
    loading.value = true
    error.value = null

    try {
      const { data, error: apiError } = await settingsApi.getSetting(key)
      
      if (apiError) {
        error.value = apiError
        return null
      }
      
      if (data) {
        // Update in the list if exists
        const index = settings.value.findIndex(s => s.key === key)
        if (index !== -1) {
          settings.value[index] = data
        } else {
          settings.value.push(data)
          total.value += 1
        }
        return data
      }
      return null
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to fetch setting',
        details: {}
      }
      return null
    } finally {
      loading.value = false
    }
  }

  const updateSetting = async (key: string, data: SettingUpdate) => {
    loading.value = true
    error.value = null

    try {
      const { data: updatedSetting, error: apiError } = await settingsApi.updateSetting(key, data)
      
      if (apiError) {
        error.value = apiError
        return null
      }
      
      if (updatedSetting) {
        // Update in the list
        const index = settings.value.findIndex(s => s.key === key)
        if (index !== -1) {
          settings.value[index] = updatedSetting
        } else {
          settings.value.push(updatedSetting)
          total.value += 1
        }
        return updatedSetting
      }
      return null
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to update setting',
        details: {}
      }
      return null
    } finally {
      loading.value = false
    }
  }

  const deleteSetting = async (key: string) => {
    loading.value = true
    error.value = null

    try {
      const { success, error: apiError } = await settingsApi.deleteSetting(key)
      
      if (apiError) {
        error.value = apiError
        return false
      }
      
      if (success) {
        // Remove from the list
        settings.value = settings.value.filter(s => s.key !== key)
        total.value -= 1
        return true
      }
      return false
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to delete setting',
        details: {}
      }
      return false
    } finally {
      loading.value = false
    }
  }

  // Helper to get a setting value by key
  const getSetting = (key: string, defaultValue = ''): string => {
    return settingsMap.value[key] || defaultValue
  }

  // Reset error
  const clearError = () => {
    error.value = null
  }

  // Reset store
  const reset = () => {
    loading.value = false
    error.value = null
    settings.value = []
    total.value = 0
  }

  return {
    // State
    loading,
    error,
    settings,
    total,

    // Computed
    settingsMap,
    hasSettings,

    // Actions
    fetchSettings,
    fetchSetting,
    updateSetting,
    deleteSetting,
    getSetting,
    clearError,
    reset
  }
})