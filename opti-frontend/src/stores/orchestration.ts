import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { orchestrationApi } from '@/api/orchestration'
import type { ApiError } from '@/types/api'
import type {
  OrchestrationRunDetailResponse,
  OrchestrationRunSummary,
  OrchestrationStatusResponse,
  OrchestrationRunStatsResponse,
} from '@/types/orchestration'

export const useOrchestrationStore = defineStore('orchestration', () => {
  const loadingStatus = ref(false)
  const loadingRuns = ref(false)
  const loadingRunDetail = ref(false)
  const loadingStats = ref(false)
  const retryingRunId = ref<string | null>(null)
  const refreshing = ref(false)
  const error = ref<ApiError | null>(null)

  const latestStatus = ref<OrchestrationStatusResponse | null>(null)
  const runs = ref<OrchestrationRunSummary[]>([])
  const stats = ref<OrchestrationRunStatsResponse | null>(null)
  const total = ref(0)
  const limit = ref(10)
  const offset = ref(0)
  const statusFilter = ref<string>('')
  const startDate = ref<string>('')
  const endDate = ref<string>('')
  const selectedRunId = ref<string | null>(null)
  const selectedRun = ref<OrchestrationRunDetailResponse | null>(null)

  const hasData = computed(() => Boolean(latestStatus.value?.latest_run) || runs.value.length > 0)
  const latestRun = computed(() => latestStatus.value?.latest_run ?? null)
  const isLoading = computed(() => loadingStatus.value || loadingRuns.value || loadingRunDetail.value || loadingStats.value)
  const currentPage = computed(() => Math.floor(offset.value / limit.value) + 1)
  const totalPages = computed(() => Math.ceil(total.value / limit.value))

  const setError = (value: ApiError | null) => {
    error.value = value
  }

  const clearError = () => setError(null)

  const fetchStatus = async () => {
    loadingStatus.value = true
    clearError()

    try {
      const { data, error: apiError } = await orchestrationApi.getStatus()
      if (apiError) {
        setError(apiError)
        return null
      }
      latestStatus.value = data
      return data
    } catch (_error) {
      setError({
        code: 'unexpected_error',
        message: 'Failed to fetch orchestration status',
        details: {},
      })
      return null
    } finally {
      loadingStatus.value = false
    }
  }

  const fetchRuns = async (params: { 
    limit?: number; 
    offset?: number; 
    status?: string; 
    start_date?: string; 
    end_date?: string; 
  } = {}) => {
    loadingRuns.value = true
    clearError()

    try {
      const nextLimit = params.limit ?? limit.value
      const nextOffset = params.offset ?? offset.value
      const nextStatus = params.status ?? (statusFilter.value || undefined)
      const nextStartDate = params.start_date ?? (startDate.value || undefined)
      const nextEndDate = params.end_date ?? (endDate.value || undefined)
      
      const { data, error: apiError } = await orchestrationApi.getRuns({
        limit: nextLimit,
        offset: nextOffset,
        status: nextStatus,
        start_date: nextStartDate,
        end_date: nextEndDate,
      })

      if (apiError) {
        setError(apiError)
        return null
      }

      if (data) {
        runs.value = data.runs
        total.value = data.total
        limit.value = data.limit
        offset.value = data.offset
        statusFilter.value = nextStatus || ''
        startDate.value = nextStartDate || ''
        endDate.value = nextEndDate || ''
      }

      return data
    } catch (_error) {
      setError({
        code: 'unexpected_error',
        message: 'Failed to fetch orchestration runs',
        details: {},
      })
      return null
    } finally {
      loadingRuns.value = false
    }
  }

  const fetchStats = async (daysBack = 7) => {
    loadingStats.value = true
    clearError()

    try {
      const { data, error: apiError } = await orchestrationApi.getStats({
        days_back: daysBack,
      })
      if (apiError) {
        setError(apiError)
        return null
      }
      stats.value = data
      return data
    } catch (_error) {
      setError({
        code: 'unexpected_error',
        message: 'Failed to fetch orchestration statistics',
        details: {},
      })
      return null
    } finally {
      loadingStats.value = false
    }
  }

  const fetchRun = async (runId: string) => {
    loadingRunDetail.value = true
    clearError()

    try {
      const { data, error: apiError } = await orchestrationApi.getRun(runId)
      if (apiError) {
        setError(apiError)
        return null
      }
      selectedRunId.value = runId
      selectedRun.value = data
      return data
    } catch (_error) {
      setError({
        code: 'unexpected_error',
        message: 'Failed to fetch orchestration run detail',
        details: {},
      })
      return null
    } finally {
      loadingRunDetail.value = false
    }
  }

  const retryRun = async (runId: string) => {
    retryingRunId.value = runId
    clearError()

    try {
      const { data, error: apiError } = await orchestrationApi.retryRun(runId)
      if (apiError) {
        setError(apiError)
        return null
      }
      await refreshAll()
      return data
    } catch (_error) {
      setError({
        code: 'unexpected_error',
        message: 'Failed to retry orchestration run',
        details: {},
      })
      return null
    } finally {
      retryingRunId.value = null
    }
  }

  const applyFilters = async () => {
    offset.value = 0
    await fetchRuns({
      limit: limit.value,
      offset: 0,
      status: statusFilter.value || undefined,
      start_date: startDate.value || undefined,
      end_date: endDate.value || undefined,
    })
  }

  const goToPage = async (page: number) => {
    const newOffset = (page - 1) * limit.value
    await fetchRuns({
      limit: limit.value,
      offset: newOffset,
      status: statusFilter.value || undefined,
      start_date: startDate.value || undefined,
      end_date: endDate.value || undefined,
    })
    // Update offset in store to reflect the current page
    offset.value = newOffset
  }

  const nextPage = async () => {
    if (currentPage.value < totalPages.value) {
      await goToPage(currentPage.value + 1)
    }
  }

  const previousPage = async () => {
    if (currentPage.value > 1) {
      await goToPage(currentPage.value - 1)
    }
  }

  const refreshAll = async () => {
    refreshing.value = true
    try {
      await fetchStatus()
      await fetchStats()
      const list = await fetchRuns({ 
        limit: limit.value, 
        offset: offset.value,
        status: statusFilter.value || undefined,
        start_date: startDate.value || undefined,
        end_date: endDate.value || undefined,
      })

      let runIdToLoad = selectedRunId.value
      if (!runIdToLoad) {
        runIdToLoad = latestStatus.value?.latest_run?.run_id ?? list?.runs?.[0]?.run_id ?? null
      }

      if (runIdToLoad) {
        await fetchRun(runIdToLoad)
      } else {
        selectedRunId.value = null
        selectedRun.value = null
      }
    } finally {
      refreshing.value = false
    }
  }

  const initialize = async () => {
    await refreshAll()
  }

  const selectRun = async (run: OrchestrationRunSummary) => {
    await fetchRun(run.run_id)
  }

  const reset = () => {
    loadingStatus.value = false
    loadingRuns.value = false
    loadingRunDetail.value = false
    loadingStats.value = false
    retryingRunId.value = null
    refreshing.value = false
    error.value = null
    latestStatus.value = null
    runs.value = []
    stats.value = null
    total.value = 0
    limit.value = 10
    offset.value = 0
    statusFilter.value = ''
    startDate.value = ''
    endDate.value = ''
    selectedRunId.value = null
    selectedRun.value = null
  }

  return {
    loadingStatus,
    loadingRuns,
    loadingRunDetail,
    loadingStats,
    retryingRunId,
    refreshing,
    error,
    latestStatus,
    runs,
    stats,
    total,
    limit,
    offset,
    statusFilter,
    startDate,
    endDate,
    selectedRunId,
    selectedRun,
    hasData,
    latestRun,
    isLoading,
    currentPage,
    totalPages,
    clearError,
    fetchStatus,
    fetchRuns,
    fetchStats,
    fetchRun,
    retryRun,
    applyFilters,
    goToPage,
    nextPage,
    previousPage,
    refreshAll,
    initialize,
    selectRun,
    reset,
  }
})
