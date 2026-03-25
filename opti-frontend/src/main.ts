import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './style.css'
import { useSettingsStore } from './stores/settings'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(router)

const settingsStore = useSettingsStore(pinia)

async function startApp() {
  try {
    await settingsStore.fetchSettings()
  } catch (err) {
    console.error('Failed to load settings:', err)
  }
  app.mount('#app')
}

startApp()
