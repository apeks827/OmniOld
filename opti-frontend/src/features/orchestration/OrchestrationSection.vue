<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <div>
        <h3 class="text-lg font-medium text-gray-900">{{ t.orchestration.title }}</h3>
        <p class="mt-1 text-sm text-gray-500">{{ t.orchestration.subtitle }}</p>
      </div>
      <button
        @click="handleRefresh"
        :disabled="orchestrationStore.refreshing"
        class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        <svg
          :class="['h-4 w-4 mr-2', orchestrationStore.refreshing ? 'animate-spin' : '']"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
        </svg>
        {{ t.orchestration.refreshButton }}
      </button>
    </div>

    <div v-if="orchestrationStore.isLoading && !orchestrationStore.hasData" class="py-12 flex justify-center">
      <svg class="animate-spin h-8 w-8 text-blue-500" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
      </svg>
    </div>

    <div v-else-if="orchestrationStore.error" class="bg-red-50 border-l-4 border-red-400 p-4">
      <div class="flex">
        <div class="flex-shrink-0">
          <svg class="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
            <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd" />
          </svg>
        </div>
        <div class="ml-3">
          <p class="text-sm text-red-700">{{ orchestrationStore.error.message }}</p>
        </div>
      </div>
    </div>

    <div v-else-if="!orchestrationStore.hasData" class="text-center py-12 bg-gray-50 rounded-lg border-2 border-dashed border-gray-300">
      <svg class="mx-auto h-12 w-12 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
      </svg>
      <h3 class="mt-2 text-sm font-medium text-gray-900">{{ t.orchestration.noRunsTitle }}</h3>
      <p class="mt-1 text-sm text-gray-500">{{ t.orchestration.noRunsDescription }}</p>
    </div>

    <template v-else>
      <!-- Stats Panel -->
      <div v-if="orchestrationStore.stats" class="bg-white rounded-lg border border-gray-200 p-6">
        <h4 class="text-sm font-medium text-gray-500 mb-4">{{ formatTemplate(t.orchestration.statPanelTitle, { days: orchestrationStore.stats.period_days }) }}</h4>
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div>
            <p class="text-2xl font-semibold text-gray-900">{{ orchestrationStore.stats.total_runs }}</p>
            <p class="text-xs text-gray-500">{{ t.orchestration.statTotalRuns }}</p>
          </div>
          <div>
            <p class="text-2xl font-semibold text-green-600">{{ orchestrationStore.stats.successful_runs }}</p>
            <p class="text-xs text-gray-500">{{ t.orchestration.statSuccessful }}</p>
          </div>
          <div>
            <p class="text-2xl font-semibold text-red-600">{{ orchestrationStore.stats.failed_runs }}</p>
            <p class="text-xs text-gray-500">{{ t.orchestration.statFailed }}</p>
          </div>
          <div>
            <p class="text-2xl font-semibold text-blue-600">{{ orchestrationStore.stats.success_rate_percent.toFixed(1) }}%</p>
            <p class="text-xs text-gray-500">{{ t.orchestration.statSuccessRate }}</p>
          </div>
        </div>
        <div v-if="orchestrationStore.stats.avg_duration_seconds" class="mt-4 pt-4 border-t border-gray-200">
          <p class="text-sm text-gray-600">
            {{ t.orchestration.statAverageDuration }}: <span class="font-medium">{{ formatDuration(orchestrationStore.stats.avg_duration_seconds) }}</span>
          </p>
        </div>
      </div>

      <!-- Filters -->
      <div class="bg-white rounded-lg border border-gray-200 p-4">
        <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">{{ t.orchestration.filterStatus }}</label>
            <select
              v-model="orchestrationStore.statusFilter"
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            >
              <option value="">{{ t.orchestration.filterAllStatuses }}</option>
              <option value="completed">{{ t.orchestration.status.completed }}</option>
              <option value="failed">{{ t.orchestration.status.failed }}</option>
              <option value="running">{{ t.orchestration.status.running }}</option>
              <option value="pending">{{ t.orchestration.status.pending }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">{{ t.orchestration.filterStartDate }}</label>
            <input
              v-model="orchestrationStore.startDate"
              type="date"
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">{{ t.orchestration.filterEndDate }}</label>
            <input
              v-model="orchestrationStore.endDate"
              type="date"
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            />
          </div>
          <div class="flex items-end">
            <button
              @click="handleApplyFilters"
              :disabled="orchestrationStore.loadingRuns"
              class="w-full px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
            >
              {{ t.orchestration.applyFilters }}
            </button>
          </div>
        </div>
      </div>

      <!-- Latest Run Card -->
      <div v-if="orchestrationStore.latestRun" class="bg-white rounded-lg border border-gray-200 p-6">
        <h4 class="text-sm font-medium text-gray-500 mb-4">{{ t.orchestration.latestRun }}</h4>

        <div class="flex items-start justify-between">
          <div class="flex-1">
            <div class="flex items-center gap-3 mb-3">
              <span
                :class="[
                  'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium',
                  statusBadgeClass(orchestrationStore.latestRun.status)
                ]"
              >
                {{ getStatusLabel(orchestrationStore.latestRun.status) }}
              </span>
              <span class="text-sm text-gray-500">
                {{ formatScopeDisplay(orchestrationStore.latestRun.scope_date, orchestrationStore.latestRun.scope_key) }}
              </span>
              <span v-if="orchestrationStore.latestRun.is_manual_retry" class="text-xs text-blue-600 bg-blue-50 px-2 py-0.5 rounded">
                {{ t.orchestration.retryBadge }}
              </span>
            </div>

            <p class="text-sm text-gray-900 mb-3">{{ getRunStatusSummary(orchestrationStore.latestRun) }}</p>

            <div class="grid grid-cols-2 gap-4 text-sm">
              <div>
                <span class="text-gray-500">{{ t.orchestration.started }}:</span>
                <span class="ml-2 text-gray-900">{{ formatDateTime(orchestrationStore.latestRun.started_at) }}</span>
              </div>
              <div>
                <span class="text-gray-500">{{ t.orchestration.duration }}:</span>
                <span class="ml-2 text-gray-900">{{ formatDuration(orchestrationStore.latestRun.duration_seconds) }}</span>
              </div>
              <div>
                <span class="text-gray-500">{{ t.orchestration.steps }}:</span>
                <span class="ml-2 text-gray-900">{{ formatTemplate(t.orchestration.stepsProgress, { completed: orchestrationStore.latestRun.steps_completed, total: orchestrationStore.latestRun.steps_total }) }}</span>
              </div>
              <div>
                <span class="text-gray-500">{{ t.orchestration.statSuccessRate }}:</span>
                <span class="ml-2 text-gray-900">{{ orchestrationStore.latestRun.success_rate.toFixed(1) }}%</span>
              </div>
              <div v-if="orchestrationStore.latestRun.steps_failed > 0 || orchestrationStore.latestRun.steps_blocked > 0" class="col-span-2 flex flex-wrap gap-2">
                <span v-if="orchestrationStore.latestRun.steps_failed > 0" class="text-red-600 font-medium">
                  {{ formatTemplate(t.orchestration.stepsFailedCount, { count: orchestrationStore.latestRun.steps_failed }) }}
                </span>
                <span v-if="orchestrationStore.latestRun.steps_blocked > 0" class="text-orange-600">
                  {{ formatTemplate(t.orchestration.stepsBlockedCount, { count: orchestrationStore.latestRun.steps_blocked }) }}
                </span>
              </div>
            </div>
          </div>
          <div v-if="orchestrationStore.latestRun.status === 'failed'" class="ml-4">
            <button
              @click="handleRetry(orchestrationStore.latestRun.run_id)"
              :disabled="orchestrationStore.retryingRunId === orchestrationStore.latestRun.run_id"
              class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
            >
              <svg class="h-4 w-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              {{ t.orchestration.retryButton }}
            </button>
          </div>
        </div>
      </div>

      <!-- Recent Runs List -->
      <div class="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <div class="px-6 py-4 border-b border-gray-200 flex items-center justify-between">
          <h4 class="text-sm font-medium text-gray-900">{{ t.orchestration.recentRuns }}</h4>
          <div v-if="orchestrationStore.totalPages > 1" class="flex items-center gap-2 text-sm text-gray-600">
            <button
              @click="orchestrationStore.previousPage()"
              :disabled="orchestrationStore.currentPage === 1 || orchestrationStore.loadingRuns"
              class="px-2 py-1 border border-gray-300 rounded disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
            >
              ←
            </button>
            <span>{{ formatTemplate(t.orchestration.pageInfo, { current: orchestrationStore.currentPage, total: orchestrationStore.totalPages }) }}</span>
            <button
              @click="orchestrationStore.nextPage()"
              :disabled="orchestrationStore.currentPage === orchestrationStore.totalPages || orchestrationStore.loadingRuns"
              class="px-2 py-1 border border-gray-300 rounded disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
            >
              →
            </button>
          </div>
        </div>

        <div class="divide-y divide-gray-200">
          <div
            v-for="run in orchestrationStore.runs"
            :key="run.run_id"
            @click="handleSelectRun(run)"
            :class="[
              'px-6 py-4 hover:bg-gray-50 cursor-pointer transition-colors',
              orchestrationStore.selectedRunId === run.run_id ? 'bg-blue-50' : ''
            ]"
          >
            <div class="flex items-center justify-between">
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-3 mb-2">
                  <span
                    :class="[
                      'inline-flex items-center px-2 py-0.5 rounded text-xs font-medium',
                      statusBadgeClass(run.status)
                    ]"
                  >
                    {{ getStatusLabel(run.status) }}
                  </span>
                  <span class="text-sm text-gray-900 font-medium">
                    {{ formatScopeDisplay(run.scope_date, run.scope_key) }}
                  </span>
                  <span v-if="run.is_manual_retry" class="text-xs text-blue-600 bg-blue-50 px-2 py-0.5 rounded">
                    {{ t.orchestration.retryBadge }}
                  </span>
                </div>
                <div class="flex items-center gap-4 text-xs text-gray-500">
                  <span>{{ formatDateTime(run.started_at) }}</span>
                  <span>{{ formatDuration(run.duration_seconds) }}</span>
                  <span>{{ formatTemplate(t.orchestration.stepsProgressShort, { completed: run.steps_completed, total: run.steps_total }) }}</span>
                  <span>{{ run.success_rate.toFixed(0) }}% {{ t.orchestration.statSuccessRate.toLowerCase() }}</span>
                </div>
              </div>
              <div class="flex items-center gap-2">
                <button
                  v-if="run.status === 'failed'"
                  @click.stop="handleRetry(run.run_id)"
                  :disabled="orchestrationStore.retryingRunId === run.run_id"
                  class="inline-flex items-center px-2 py-1 border border-gray-300 shadow-sm text-xs font-medium rounded text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
                >
                  {{ t.orchestration.retryButton }}
                </button>
                <svg class="h-5 w-5 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
                </svg>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Run Detail -->
      <div v-if="orchestrationStore.selectedRun" class="bg-white rounded-lg border border-gray-200 p-6">
        <h4 class="text-sm font-medium text-gray-900 mb-4">{{ t.orchestration.runDetail }}</h4>

        <div class="space-y-4">
          <div
            v-for="step in orchestrationStore.selectedRun.steps"
            :key="step.step_name"
            class="border border-gray-200 rounded-lg p-4"
          >
            <div class="flex items-start justify-between mb-2">
              <div class="flex-1">
                <div class="flex items-center gap-3 mb-1">
                  <span class="text-sm font-medium text-gray-900">{{ getStepLabel(step.step_name) }}</span>
                  <span
                    :class="[
                      'inline-flex items-center px-2 py-0.5 rounded text-xs font-medium',
                      statusBadgeClass(step.status)
                    ]"
                  >
                    {{ getStatusLabel(step.status) }}
                  </span>
                </div>
                <div v-if="step.started_at" class="text-xs text-gray-500">
                  {{ formatDateTime(step.started_at) }}
                  <span v-if="step.duration_seconds !== null" class="ml-2">
                    ({{ formatDuration(step.duration_seconds) }})
                  </span>
                </div>
              </div>
            </div>

            <div v-if="step.status === 'blocked'" class="mt-3 text-sm text-orange-700 bg-orange-50 border border-orange-200 rounded-md px-3 py-2">
              {{ t.orchestration.blockedReason }}
            </div>

            <div v-if="step.summary" class="mt-3 text-sm">
              <p class="text-gray-900">{{ getStepHeadline(step) }}</p>
              <div v-if="step.summary.metrics.length > 0" class="mt-2 flex flex-wrap gap-3">
                <span
                  v-for="metric in step.summary.metrics"
                  :key="metric.key"
                  class="inline-flex items-center text-xs text-gray-600"
                >
                  <span class="font-medium">{{ getMetricLabel(step.step_name, metric.key, metric.label) }}:</span>
                  <span class="ml-1">{{ metric.value }}</span>
                </span>
              </div>
            </div>

            <div v-if="step.attempts.length > 0 && step.status === 'failed'" class="mt-3 pt-3 border-t border-gray-200">
              <details class="text-sm">
                <summary class="cursor-pointer text-gray-700 font-medium">
                  {{ t.orchestration.attempts }} ({{ step.attempts.length }})
                </summary>
                <div class="mt-2 space-y-2">
                  <div
                    v-for="attempt in step.attempts"
                    :key="attempt.attempt_number"
                    class="pl-4 border-l-2 border-gray-200"
                  >
                    <div class="text-xs text-gray-500 mb-1">
                      {{ formatTemplate(t.orchestration.attemptNumber, { number: attempt.attempt_number }) }}
                    </div>
                    <div v-if="attempt.error_message" class="text-xs text-red-600">
                      <span class="font-medium">{{ t.orchestration.errorMessage }}:</span>
                      {{ attempt.error_message }}
                    </div>
                    <div v-if="attempt.error_code" class="text-xs text-gray-500">
                      <span class="font-medium">{{ t.orchestration.errorCode }}:</span>
                      {{ attempt.error_code }}
                    </div>
                  </div>
                </div>
              </details>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useOrchestrationStore } from '@/stores/orchestration'
import { useLanguage } from '@/composables/useLanguage'
import type {
  OrchestrationRunSummary,
  OrchestrationStatusType,
  OrchestrationStepDetailResponse,
} from '@/types/orchestration'

const orchestrationStore = useOrchestrationStore()
const { t, currentLanguage } = useLanguage()

onMounted(async () => {
  await orchestrationStore.initialize()
})

onUnmounted(() => {
  orchestrationStore.clearError()
})

const handleRefresh = async () => {
  await orchestrationStore.refreshAll()
}

const handleApplyFilters = async () => {
  await orchestrationStore.applyFilters()
}

const handleSelectRun = async (run: OrchestrationRunSummary) => {
  await orchestrationStore.selectRun(run)
}

const handleRetry = async (runId: string) => {
  await orchestrationStore.retryRun(runId)
}

const statusBadgeClass = (status: string): string => {
  const classes: Record<string, string> = {
    completed: 'bg-green-100 text-green-800',
    running: 'bg-blue-100 text-blue-800',
    failed: 'bg-red-100 text-red-800',
    pending: 'bg-gray-100 text-gray-800',
    blocked: 'bg-orange-100 text-orange-800',
    cancelled: 'bg-gray-100 text-gray-600',
    skipped: 'bg-gray-100 text-gray-500',
  }
  return classes[status] || 'bg-gray-100 text-gray-800'
}

const formatTemplate = (template: string, values: Record<string, string | number>): string => {
  return Object.entries(values).reduce((result, [key, value]) => {
    return result.replaceAll(`{${key}}`, String(value))
  }, template)
}

const getStatusLabel = (status: string): string => {
  const statusLabels = t.value.orchestration.status as Record<string, string>
  return statusLabels[status] || status
}

const getStepLabel = (stepName: string): string => {
  const stepLabels = t.value.orchestration.stepLabels as Record<string, string>
  return stepLabels[stepName] || stepName
}

const getRunStatusSummary = (run: OrchestrationRunSummary): string => {
  const summary = run.status_summary

  if (summary === 'completed_successfully') {
    return t.value.orchestration.completedSuccessfully
  }

  if (summary.startsWith('failed_in:')) {
    const stepName = summary.slice('failed_in:'.length)
    return formatTemplate(t.value.orchestration.failedIn, { step: getStepLabel(stepName) })
  }

  if (summary.startsWith('running_step:')) {
    const stepName = summary.slice('running_step:'.length)
    return formatTemplate(t.value.orchestration.runningStep, { step: getStepLabel(stepName) })
  }

  if (summary === 'failed') {
    return getStatusLabel('failed')
  }

  if (summary === 'running') {
    return getStatusLabel('running')
  }

  if (summary === 'pending') {
    return getStatusLabel('pending')
  }

  if (summary === 'blocked') {
    return getStatusLabel('blocked')
  }

  if (summary === 'cancelled') {
    return getStatusLabel('cancelled')
  }

  if (summary === 'skipped') {
    return getStatusLabel('skipped')
  }

  return summary
}

const formatDateTime = (isoString: string): string => {
  const date = new Date(isoString)
  const locale = currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US'
  return date.toLocaleString(locale, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const formatDuration = (seconds: number | null): string => {
  if (seconds === null) return '—'
  if (seconds < 60) {
    return formatTemplate(t.value.orchestration.durationSeconds, { seconds })
  }
  const minutes = Math.floor(seconds / 60)
  const remainingSeconds = seconds % 60
  if (remainingSeconds === 0) {
    return formatTemplate(t.value.orchestration.durationMinutes, { minutes })
  }
  return formatTemplate(t.value.orchestration.durationMinutesSeconds, {
    minutes,
    seconds: remainingSeconds,
  })
}

const getMetricLabel = (stepName: string, metricKey: string, fallback: string): string => {
  const labels = t.value.orchestration.metricLabels as Record<string, string>

  if (stepName === 'daily_review_materialization' && metricKey === 'mode') {
    return labels.mode
  }

  return labels[metricKey] || fallback
}

const getStepHeadline = (step: OrchestrationStepDetailResponse): string => {
  if (step.status === 'blocked') {
    return t.value.orchestration.blockedReason
  }

  const raw = step.summary?.raw
  const summaryText = t.value.orchestration.summaryHeadlines

  if (raw && typeof raw === 'object') {
    if (step.step_name === 'inbox_batch') {
      const processedCount = Number(raw.processed_count ?? 0)
      return formatTemplate(summaryText.inboxProcessed, { count: processedCount })
    }

    if (step.step_name === 'task_scoring') {
      const scoredCount = Number(raw.scored_count ?? raw.pending_count ?? 0)
      return formatTemplate(summaryText.tasksScored, { count: scoredCount })
    }

    if (step.step_name === 'daily_explanation') {
      const bottleneck = typeof raw.bottleneck === 'string' ? raw.bottleneck.trim() : ''
      if (bottleneck) {
        return formatTemplate(summaryText.bottleneckIdentified, { value: bottleneck })
      }
      return summaryText.dailyExplanationGenerated
    }

    if (step.step_name === 'adaptive_suggestions') {
      const adaptationCount = Array.isArray(raw.adaptation_candidates)
        ? raw.adaptation_candidates.length
        : Number(raw.adaptation_count ?? 0)
      const taskCount = Array.isArray(raw.task_candidates)
        ? raw.task_candidates.length
        : Number(raw.task_count ?? 0)
      return formatTemplate(summaryText.suggestionsGenerated, {
        adaptations: adaptationCount,
        tasks: taskCount,
      })
    }

    if (step.step_name === 'daily_review_materialization') {
      const createdNew = raw.created_new === true
      return createdNew ? summaryText.dailyReviewCreated : summaryText.dailyReviewUpdated
    }
  }

  // Handle backend translation key or fallback
  const headline = step.summary?.headline
  if (headline === 'step_completed' || headline === 'Step completed') {
    return summaryText.stepCompleted
  }
  return headline || summaryText.stepCompleted
}

const formatScopeDisplay = (scopeDate: string | null, scopeKey: string): string => {
  const locale = currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US'

  if (scopeDate) {
    const date = new Date(scopeDate)
    return date.toLocaleDateString(locale, {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    })
  }

  if (scopeKey.startsWith('day:')) {
    const value = scopeKey.split(':', 2)[1]
    if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
      const date = new Date(value)
      return date.toLocaleDateString(locale, {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    return t.value.orchestration.invalidScope
  }

  return t.value.orchestration.invalidScope
}
</script>
