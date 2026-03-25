import { ru } from './ru'
import { en } from './en'

export type Translations = typeof ru

export const translations = {
  ru,
  en
}

export type SupportedLanguage = keyof typeof translations
