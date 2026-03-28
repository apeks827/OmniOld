// Phase 7 Adaptive Suggestions types

export type BottleneckType =
  | 'capacity_mismatch'
  | 'focus_fragmentation'
  | 'unexpected_meetings'
  | 'low_energy_afternoon'
  | 'overestimation'
  | 'switching_overload'
  | 'admin_leakage'
  | 'unexpected_events'
  | 'procrastination'
  | 'technical_blocks';

export type CandidateKind =
  | 'reduce_scope'
  | 'schedule_buffer'
  | 'increase_energy'
  | 'delegate_task'
  | 'create_min_viable_version'
  | 'task_to_calendar';

export type SuggestionStatus = 'pending' | 'accepted' | 'dismissed';

export type TaskPriority = 'low' | 'medium' | 'high';

// Stage 13 Phase 5 frontend types

export type AttachmentType = 'errand_batch' | 'related_work' | 'event_attached';

export type MaterializationOption = 'create_today' | 'create_tomorrow' | 'attach_to_task';

export interface AttachmentOpportunity {
  attachment_type: AttachmentType;
  target_task_id: string | null;
  target_task_title: string | null;
  confidence: number;
  group_reason: string | null;
}

export interface DayContextWarning {
  detected: boolean;
  reason: string;
  suggestion: string;
}

export interface TaskCandidateGroup {
  group_id: string;
  group_type: AttachmentType;
  candidate_ids: string[];
  group_reason: string;
}

export interface ExecutionExplanation {
  summary_text: string;
  primary_bottleneck: BottleneckType;
  contributing_factors: BottleneckType[];
  evidence_refs: string[];
}

export interface AdaptationActionSpec {
  action_type: string;
  payload: Record<string, unknown>;
}

export interface AppliedAdaptationResult {
  entity_type: string;
  entity_id: string;
  payload: Record<string, unknown>;
}

export interface AdaptationAcceptanceInfo {
  can_accept: boolean;
  reason_code: string | null;
  reason_text: {
    ru: string;
    en: string;
  } | null;
}

export interface AdaptationCandidate {
  id: string;
  candidate_kind: CandidateKind;
  target_ref: string | null;
  proposed_change: string;
  reason_summary: string;
  status: SuggestionStatus;
  can_accept: boolean;
  acceptance?: AdaptationAcceptanceInfo | null;
  action_spec?: AdaptationActionSpec | null;
  applied_entity_type: string | null;
  applied_entity_id: string | null;
  applied_result?: AppliedAdaptationResult | null;
  applied_at?: string | null;
  created_at: string;
}

export interface TaskCandidate {
  id: string;
  text: string;
  priority: TaskPriority;
  reason_summary: string;
  status: SuggestionStatus;
  materialized_task_id: string | null;
  estimated_duration_minutes: number | null;
  tags: string[] | null;
  placement_json: PlacementRecommendation | null;
  created_at: string;
  attachment_opportunities?: AttachmentOpportunity[];
}

export interface PlacementRecommendation {
  recommended_start_time: string;
  confidence: 'high' | 'medium' | 'low';
  reason: string;
  context_hint: 'after_meeting' | 'morning_block' | 'evening_slot' | 'afternoon_block' | 'before_meeting' | null;
  free_window?: {
    start: string;
    end: string;
  };
}

export interface DailyReview {
  id: string;
  date: string;
  summary_text: string;
  primary_bottleneck: BottleneckType;
  contributing_factors: BottleneckType[];
  evidence_refs: string[];
  created_at: string;
  last_suggestions_generated_at: string | null;
  orchestration_run_id: string | null;
}

export interface DailyReviewResponse {
  review: DailyReview;
  adaptation_candidates: AdaptationCandidate[];
  task_candidates: TaskCandidate[];
  task_candidate_groups: TaskCandidateGroup[];
}

export interface GenerateDailyReviewResponse {
  execution_explanation: ExecutionExplanation;
  adaptation_candidates: AdaptationCandidate[];
  task_candidates: TaskCandidate[];
}

export interface SimilarTaskInfo {
  id: string;
  title: string;
  created_at: string;
  similarity_score: number;
}

export interface DuplicateWarning {
  detected: boolean;
  similar_tasks: SimilarTaskInfo[];
}

export interface TaskCandidateAcceptResponse {
  message: string;
  candidate: TaskCandidate;
  task_id: string;
  task_created: boolean;
  duplicate_warning?: DuplicateWarning | null;
  materialization_option?: MaterializationOption;
  recommended_option?: MaterializationOption | null;
  attachment_opportunities?: AttachmentOpportunity[];
  day_context_warning?: DayContextWarning | null;
}

export interface AdaptationCandidateAcceptResponse {
  message: string;
  candidate: AdaptationCandidate;
  applied_entity_type: string;
  applied_entity_id: string;
  mutation_applied: boolean;
}

export interface GroupAcceptedItem {
  candidate_id: string;
  task_id: string;
}

export interface GroupFailedItem {
  candidate_id: string;
  reason: string;
}

export interface GroupAcceptanceResponse {
  message: string;
  group_id: string;
  accepted_count: number;
  failed_count: number;
  accepted: GroupAcceptedItem[];
  failures: GroupFailedItem[];
  shared_batch_tag: string;
  duplicate_warnings: Array<{
    candidate_id: string;
    detected: boolean;
    similar_tasks: SimilarTaskInfo[];
  }>;
}
