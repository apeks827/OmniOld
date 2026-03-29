import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './style.css'
import { useSettingsStore } from './stores/settings'
import { useAuthStore } from './stores/auth'
import { useUiStore } from './stores/ui'
import { errorReporter } from './services/errorReporter'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(router)

// Detect Telegram WebApp environment early
const uiStore = useUiStore(pinia)
uiStore.detectTelegramEnvironment()

const authStore = useAuthStore(pinia)

router.beforeEach((to, from, next) => {
  errorReporter.trackAction('route-navigation', {
    from: from.fullPath,
    to: to.fullPath,
    route_name: String(to.name || ''),
  })
  next()
})

if (typeof window !== 'undefined') {
  window.addEventListener('click', (event) => {
    const target = event.target as HTMLElement | null
    errorReporter.trackAction('click', {
      tag: target?.tagName,
      text: target?.textContent?.slice(0, 100),
      id: target?.id,
      class: target?.className,
    })
  }, true)
}

app.config.errorHandler = (err, instance, info) => {
  console.error('[Vue Error Handler]', {
    error: err,
    errorMessage: err instanceof Error ? err.message : String(err),
    errorStack: err instanceof Error ? err.stack : undefined,
    component: instance?.$options?.name || instance?.$options?.__name || 'Unknown',
    info,
    timestamp: new Date().toISOString(),
  })

  void errorReporter.reportVueError(
    err,
    instance?.$options?.name || instance?.$options?.__name || 'Unknown',
    info,
    {
      correlationId: errorReporter.getLastCorrelationId(),
    }
  )
}

app.config.warnHandler = (msg, instance, trace) => {
  if (import.meta.env.DEV) {
    console.warn('[Vue Warning]', {
      message: msg,
      component: instance?.$options?.name || instance?.$options?.__name || 'Unknown',
      trace,
      timestamp: new Date().toISOString(),
    })
  }
}

window.addEventListener('unhandledrejection', (event) => {
  console.error('[Unhandled Promise Rejection]', {
    reason: event.reason,
    reasonMessage: event.reason instanceof Error ? event.reason.message : String(event.reason),
    reasonStack: event.reason instanceof Error ? event.reason.stack : undefined,
    timestamp: new Date().toISOString(),
  })

  if (event.reason instanceof Error) {
    void errorReporter.reportError(event.reason, {
      level: 'WARNING',
      context: {
        type: 'unhandled_rejection',
      },
      correlationId: errorReporter.getLastCorrelationId(),
    })
  } else {
    void errorReporter.report('UnhandledPromiseRejection', String(event.reason), {
      level: 'WARNING',
      context: {
        type: 'unhandled_rejection',
      },
      correlationId: errorReporter.getLastCorrelationId(),
    })
  }

  event.preventDefault()
})

const settingsStore = useSettingsStore(pinia)

async function startApp() {
  try {
    // Initialize auth first so routing and API behavior are aligned
    await authStore.initializeAuth()

    if (authStore.isAuthenticated) {
      await settingsStore.fetchSettings()
    }
  } catch (err) {
    console.error('[App Startup] Failed to initialize app:', {
      error: err,
      errorMessage: err instanceof Error ? err.message : String(err),
      errorStack: err instanceof Error ? err.stack : undefined,
      timestamp: new Date().toISOString(),
    })

    void errorReporter.reportError(err instanceof Error ? err : new Error(String(err)), {
      level: 'CRITICAL',
      context: {
        location: 'app-startup',
        component: 'AppInitialization',
      },
      correlationId: errorReporter.getLastCorrelationId(),
    })
  }

  app.mount('#app')
}

void startApp()
