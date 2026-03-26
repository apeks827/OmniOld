import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { orchestrationApi } from '@/api/orchestration'
import type { ApiError } from '@/types/api'
import type {
  OrchestrationRunDetailResponse,
  OrchestrationRunSummary,
  OrchestrationStatusResponse,
} from '@/types/orchestration'

export const useOrchestrationStore = defineStore('orchestration', () => {
  const loadingStatus = ref(false)
  const loadingRuns = ref(false)
  const loadingRunDetail = ref(false)
  const refreshing = ref(false)
  const error = ref<ApiError | null>(null)

  const latestStatus = ref<OrchestrationStatusResponse | null>(null)
  const runs = ref<OrchestrationRunSummary[]>([])
  const total = ref(0)
  const limit = ref(10)
  const offset = ref(0)
  const selectedRunId = ref<string | null>(null)
  const selectedRun = ref<OrchestrationRunDetailResponse | null>(null)

  const hasData = computed(() => Boolean(latestStatus.value?.latest_run) || runs.value.length > 0)
  const latestRun = computed(() => latestStatus.value?.latest_run ?? null)
  const isLoading = computed(() => loadingStatus.value || loadingRuns.value || loadingRunDetail.value)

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

  const fetchRuns = async (params: { limit?: number; offset?: number; status?: string } = {}) => {
    loadingRuns.value = true
    clearError()

    try {
      const nextLimit = params.limit ?? limit.value
      const nextOffset = params.offset ?? offset.value
      const { data, error: apiError } = await orchestrationApi.getRuns({
        limit: nextLimit,
        offset: nextOffset,
        status: params.status,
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

  const refreshAll = async () => {
    refreshing.value = true
    try {
      await fetchStatus()
      const list = await fetchRuns({ limit: limit.value, offset: offset.value })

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
    refreshing.value = false
    error.value = null
    latestStatus.value = null
    runs.value = []
    total.value = 0
    limit.value = 10
    offset.value = 0
    selectedRunId.value = null
    selectedRun.value = null
  }

  return {
    loadingStatus,
    loadingRuns,
    loadingRunDetail,
    refreshing,
    error,
    latestStatus,
    runs,
    total,
    limit,
    offset,
    selectedRunId,
    selectedRun,
    hasData,
    latestRun,
    isLoading,
    clearError,
    fetchStatus,
    fetchRuns,
    fetchRun,
    refreshAll,
    initialize,
    selectRun,
    reset,
  }
})
