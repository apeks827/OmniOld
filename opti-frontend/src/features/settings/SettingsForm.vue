<template>
  <div class="space-y-6">
    <!-- Theme Setting -->
    <div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
      <h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{{ t.settings.appearance.title }}</h3>
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            {{ t.settings.appearance.theme }}
          </label>
          <select
            v-model="form.theme"
            @change="saveSetting('theme')"
            class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
          >
            <option value="system">{{ t.settings.theme.system }}</option>
            <option value="light">{{ t.settings.theme.light }}</option>
            <option value="dark">{{ t.settings.theme.dark }}</option>
          </select>
        </div>
      </div>
    </div>

    <!-- Notifications Setting -->
    <div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
      <h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{{ t.settings.notifications.title }}</h3>
      <div class="flex items-center justify-between">
        <span class="text-sm font-medium text-gray-700 dark:text-gray-300">
          {{ t.settings.notifications.enable }}
        </span>
        <button
          @click="toggleNotificationSetting"
          :class="[
            form.notifications_enabled === 'true' ? 'bg-blue-600' : 'bg-gray-200',
            'relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2'
          ]"
        >
          <span
            :class="[
              form.notifications_enabled === 'true' ? 'translate-x-5' : 'translate-x-0',
              'pointer-events-none relative inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out'
            ]"
          >
            <span
              :class="[
                form.notifications_enabled === 'true' ? 'opacity-0 duration-100 ease-out' : 'opacity-100 duration-200 ease-in',
                'absolute inset-0 flex h-full w-full items-center justify-center transition-opacity'
              ]"
              aria-hidden="true"
            >
              <svg class="h-3 w-3 text-gray-400" fill="none" viewBox="0 0 12 12">
                <path d="M4 8l2-2m0 0l2-2M6 6L4 4m2 2l2 2" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </span>
            <span
              :class="[
                form.notifications_enabled === 'true' ? 'opacity-100 duration-200 ease-in' : 'opacity-0 duration-100 ease-out',
                'absolute inset-0 flex h-full w-full items-center justify-center transition-opacity'
              ]"
              aria-hidden="true"
            >
              <svg class="h-3 w-3 text-blue-600" fill="currentColor" viewBox="0 0 12 12">
                <path d="M3.707 5.293a1 1 0 00-1.414 1.414l1.414-1.414zM5 8l-.707.707a1 1 0 001.414 0L5 8zm4.707-3.293a1 1 0 00-1.414-1.414l1.414 1.414zm-7.414 2l2 2 1.414-1.414-2-2-1.414 1.414zm3.414 2l4-4-1.414-1.414-4 4 1.414 1.414z"/>
              </svg>
            </span>
          </span>
        </button>
      </div>
    </div>

    <!-- Language Setting -->
    <div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
      <h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{{ t.settings.language.title }}</h3>
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            {{ t.settings.language.label }}
          </label>
          <select
            v-model="form.language"
            @change="saveSetting('language')"
            class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
          >
            <option value="ru">{{ t.settings.languageOptions.russian }}</option>
            <option value="en">{{ t.settings.languageOptions.english }}</option>
          </select>
        </div>
      </div>
    </div>

    <!-- Date & Time Format Settings -->
    <div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
      <h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{{ t.settings.dateTime.title }}</h3>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            {{ t.settings.dateTime.dateFormat }}
          </label>
          <select
            v-model="form.date_format"
            @change="saveSetting('date_format')"
            class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
          >
            <option value="YYYY-MM-DD">YYYY-MM-DD</option>
            <option value="DD/MM/YYYY">DD/MM/YYYY</option>
            <option value="MM/DD/YYYY">MM/DD/YYYY</option>
            <option value="DD.MM.YYYY">DD.MM.YYYY</option>
          </select>
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            {{ t.settings.dateTime.timeFormat }}
          </label>
          <select
            v-model="form.time_format"
            @change="saveSetting('time_format')"
            class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
          >
            <option value="24h">{{ t.settings.timeFormat.h24 }}</option>
            <option value="12h">{{ t.settings.timeFormat.h12 }}</option>
          </select>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, onMounted, watch } from 'vue'
import { useSettingsStore } from '@/stores/settings'
import { useLanguage } from '@/composables/useLanguage'
import { SETTING_KEYS, DEFAULT_SETTINGS } from '@/types/settings'

const settingsStore = useSettingsStore()
const { t } = useLanguage()

// Initialize form with default values
const form = reactive({
  theme: DEFAULT_SETTINGS[SETTING_KEYS.THEME],
  notifications_enabled: DEFAULT_SETTINGS[SETTING_KEYS.NOTIFICATIONS_ENABLED],
  language: DEFAULT_SETTINGS[SETTING_KEYS.LANGUAGE],
  date_format: DEFAULT_SETTINGS[SETTING_KEYS.DATE_FORMAT],
  time_format: DEFAULT_SETTINGS[SETTING_KEYS.TIME_FORMAT]
})

// Load current settings
onMounted(async () => {
  await settingsStore.fetchSettings()
  updateFormFromStore()
})

// Update form when settings change
const updateFormFromStore = () => {
  form.theme = settingsStore.getSetting(SETTING_KEYS.THEME, DEFAULT_SETTINGS[SETTING_KEYS.THEME])
  form.notifications_enabled = settingsStore.getSetting(SETTING_KEYS.NOTIFICATIONS_ENABLED, DEFAULT_SETTINGS[SETTING_KEYS.NOTIFICATIONS_ENABLED])
  form.language = settingsStore.getSetting(SETTING_KEYS.LANGUAGE, DEFAULT_SETTINGS[SETTING_KEYS.LANGUAGE])
  form.date_format = settingsStore.getSetting(SETTING_KEYS.DATE_FORMAT, DEFAULT_SETTINGS[SETTING_KEYS.DATE_FORMAT])
  form.time_format = settingsStore.getSetting(SETTING_KEYS.TIME_FORMAT, DEFAULT_SETTINGS[SETTING_KEYS.TIME_FORMAT])
}

// Save a setting
const saveSetting = async (key: string) => {
  const value = form[key as keyof typeof form]
  await settingsStore.updateSetting(key, { value })
}

// Toggle notification setting
const toggleNotificationSetting = async () => {
  form.notifications_enabled = form.notifications_enabled === 'true' ? 'false' : 'true'
  await saveSetting(SETTING_KEYS.NOTIFICATIONS_ENABLED)
}

// Watch for changes in store and update form accordingly
watch(() => settingsStore.settings, () => {
  updateFormFromStore()
}, { deep: true })
</script>
