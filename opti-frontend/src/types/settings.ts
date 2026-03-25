export interface Setting {
  key: string
  value: string
  updated_at: string
}

export interface SettingsListResponse {
  settings: Setting[]
  total: number
}

export interface SettingUpdate {
  value: string
}

// Common setting keys
export const SETTING_KEYS = {
  THEME: 'theme',
  NOTIFICATIONS_ENABLED: 'notifications_enabled',
  LANGUAGE: 'language',
  DATE_FORMAT: 'date_format',
  TIME_FORMAT: 'time_format',
} as const

// Default settings
export const DEFAULT_SETTINGS: Record<string, string> = {
  [SETTING_KEYS.THEME]: 'system',
  [SETTING_KEYS.NOTIFICATIONS_ENABLED]: 'true',
  [SETTING_KEYS.LANGUAGE]: 'ru',
  [SETTING_KEYS.DATE_FORMAT]: 'YYYY-MM-DD',
  [SETTING_KEYS.TIME_FORMAT]: '24h',
}