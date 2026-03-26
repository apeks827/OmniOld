export interface OrchestrationPipelineInfo {
  key: string
  label: string
}

export interface OrchestrationScheduleInfo {
  mode: string
  nominal_local_time: string
  visibility: string
}

export interface OrchestrationFailureSummary {
  step_name: string
  step_label: string
  error_code: string | null
  error_message: string | null
}

export interface OrchestrationRunSummary {
  run_id: string
  scope_key: string
  scope_date: string | null
  status: string
  started_at: string
  finished_at: string | null
  duration_seconds: number | null
  steps_total: number
  steps_completed: number
  steps_failed: number
  steps_blocked: number
  active_step: string | null
  failure_summary: OrchestrationFailureSummary | null
  status_summary: string
  step_count: number
  success_rate: number
  is_manual_retry: boolean
  trigger_source: string
  error_summary: string | null
}

export interface OrchestrationStatusResponse {
  pipeline: OrchestrationPipelineInfo
  schedule: OrchestrationScheduleInfo
  latest_run: OrchestrationRunSummary | null
}

export interface OrchestrationRunListResponse {
  runs: OrchestrationRunSummary[]
  total: number
  limit: number
  offset: number
}

export interface OrchestrationRunStatsResponse {
  period_days: number
  total_runs: number
  successful_runs: number
  failed_runs: number
  avg_duration_seconds: number | null
  success_rate_percent: number
  failure_reasons: Record<string, number>
}

export interface OrchestrationMetricBlock {
  key: string
  label: string
  value: any
}

export interface OrchestrationStepSummaryBlock {
  headline: string
  metrics: OrchestrationMetricBlock[]
  raw: Record<string, any> | null
}

export interface OrchestrationStepAttemptResponse {
  attempt_number: number
  status: string
  started_at: string
  finished_at: string | null
  duration_seconds: number | null
  error_code: string | null
  error_message: string | null
  error_details: any | null
}

export interface OrchestrationStepDetailResponse {
  step_name: string
  step_label: string
  sequence: number
  status: string
  depends_on: string[]
  started_at: string | null
  finished_at: string | null
  duration_seconds: number | null
  summary: OrchestrationStepSummaryBlock | null
  attempts: OrchestrationStepAttemptResponse[]
}

export interface OrchestrationTriggerInfo {
  source: string
}

export interface OrchestrationRunDetailEnvelope {
  run_id: string
  scope_key: string
  scope_date: string | null
  status: string
  started_at: string
  finished_at: string | null
  duration_seconds: number | null
  steps_total: number
  steps_completed: number
  steps_failed: number
  steps_blocked: number
  active_step: string | null
  failure_summary: OrchestrationFailureSummary | null
  status_summary: string
  trigger: OrchestrationTriggerInfo
}

export interface OrchestrationRunDetailResponse {
  run: OrchestrationRunDetailEnvelope
  steps: OrchestrationStepDetailResponse[]
}

export const ORCHESTRATION_STATUS = {
  PENDING: 'pending',
  RUNNING: 'running',
  COMPLETED: 'completed',
  FAILED: 'failed',
  CANCELLED: 'cancelled',
  BLOCKED: 'blocked',
  SKIPPED: 'skipped',
} as const

export type OrchestrationStatusType = typeof ORCHESTRATION_STATUS[keyof typeof ORCHESTRATION_STATUS]
