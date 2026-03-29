import axios, { AxiosError, AxiosHeaders } from 'axios'
import type { ApiError } from '@/types/api'
import { errorReporter } from '@/services/errorReporter'
import { useUiStore } from '@/stores/ui'

const apiClient = axios.create({
  baseURL: (import.meta as any).env.VITE_API_BASE_URL ?? '/',
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
})

apiClient.interceptors.request.use(
  (config) => {
    const uiStore = useUiStore()
    const initData = uiStore.telegramInitData

    if (initData) {
      const headers =
        config.headers instanceof AxiosHeaders ? config.headers : AxiosHeaders.from(config.headers ?? {})
      headers.set('X-Telegram-InitData', initData)
      config.headers = headers
    }

    return config
  },
  (error) => Promise.reject(error),
)

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 || error.response?.status === 403) {
      const uiStore = useUiStore()
      if (!uiStore.isTelegramWebApp && typeof window !== 'undefined' && window.location.pathname !== '/auth-required') {
        uiStore.setRequiresTelegramAuth(true)
        window.location.href = '/auth-required'
      }
    }
    return Promise.reject(error)
  },
)

interface ErrorLogEntry {
  timestamp: string
  error: ApiError
  url?: string
  method?: string
  correlationId?: string
}

const errorLog: ErrorLogEntry[] = []
const MAX_ERROR_LOG_SIZE = 100

function logError(error: ApiError, url?: string, method?: string, correlationId?: string) {
  const entry: ErrorLogEntry = {
    timestamp: new Date().toISOString(),
    error,
    url,
    method,
    correlationId,
  }

  errorLog.push(entry)
  if (errorLog.length > MAX_ERROR_LOG_SIZE) {
    errorLog.shift()
  }

  console.error('[API Error]', {
    code: error.code,
    message: error.message,
    details: error.details,
    url,
    method,
    correlationId,
    timestamp: entry.timestamp,
  })

  errorReporter.reportApiError(error.code, error.message, {
    correlationId,
    url,
    method,
    statusCode: typeof error.details?.status === 'number' ? error.details.status : undefined,
  })
}

export function getErrorLog(): ErrorLogEntry[] {
  return [...errorLog]
}

export function clearErrorLog(): void {
  errorLog.length = 0
}

export function getErrorFrequency(timeWindowMs: number = 60000): number {
  const now = Date.now()
  const cutoff = now - timeWindowMs
  return errorLog.filter((e) => new Date(e.timestamp).getTime() > cutoff).length
}

export function toApiError(error: unknown): ApiError {
  let apiError: ApiError
  let url: string | undefined
  let method: string | undefined
  let correlationId: string | undefined

  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<ApiError>
    const responseError = axiosError.response?.data

    url = axiosError.config?.url
    method = axiosError.config?.method
    correlationId = axiosError.response?.headers['x-correlation-id']

    if (responseError && typeof responseError.code === 'string' && typeof responseError.message === 'string') {
      apiError = responseError
    } else {
      apiError = {
        code: 'http_error',
        message: axiosError.message || 'Request failed',
        details: {
          status: axiosError.response?.status,
          url,
          method,
          correlationId,
        },
      }
    }
  } else if (error instanceof Error) {
    apiError = {
      code: 'unknown_error',
      message: error.message,
      details: {},
    }
  } else {
    apiError = {
      code: 'unknown_error',
      message: 'Unknown error',
      details: {},
    }
  }

  logError(apiError, url, method, correlationId)

  return apiError
}

export default apiClient
