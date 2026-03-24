import axios, { AxiosError } from 'axios'
import type { ApiError } from '@/types/api'

const apiClient = axios.create({
  baseURL: (import.meta as any).env.VITE_API_BASE_URL ?? 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json'
  }
})

export function toApiError(error: unknown): ApiError {
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<ApiError>
    const responseError = axiosError.response?.data

    if (responseError && typeof responseError.code === 'string' && typeof responseError.message === 'string') {
      return responseError
    }

    return {
      code: 'http_error',
      message: axiosError.message || 'Request failed',
      details: {
        status: axiosError.response?.status,
        url: axiosError.config?.url,
        method: axiosError.config?.method
      }
    }
  }

  if (error instanceof Error) {
    return {
      code: 'unknown_error',
      message: error.message,
      details: {}
    }
  }

  return {
    code: 'unknown_error',
    message: 'Unknown error',
    details: {}
  }
}

export default apiClient
