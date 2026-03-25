import { computed } from 'vue'
import { useSettingsStore } from '@/stores/settings'
import { translations, type SupportedLanguage, type Translations } from '@/lang'

export function useLanguage() {
  const settingsStore = useSettingsStore()

  const currentLanguage = computed<SupportedLanguage>(() => {
    // Cast the setting value to any first then to SupportedLanguage to avoid strict TS errors during build
    const lang = settingsStore.getSetting('language', 'ru') as any
    return (lang === 'en' || lang === 'ru') ? (lang as SupportedLanguage) : 'ru'
  })

  const t = computed<Translations>(() => {
    return translations[currentLanguage.value]
  })

  const setLanguage = async (lang: SupportedLanguage) => {
    await settingsStore.updateSetting('language', { value: lang })
  }

  return {
    currentLanguage,
    t,
    setLanguage
  }
}
