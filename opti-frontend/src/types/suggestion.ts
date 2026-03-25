// Phase 7 Adaptive Suggestions types

export type BottleneckType =
  | 'capacity_mismatch'
  | 'focus_fragmentation'
  | 'unexpected_meetings'
  | 'low_energy_afternoon'
  | 'overestimation';

export type CandidateKind =
  | 'reduce_scope'
  | 'schedule_buffer'
  | 'increase_energy'
  | 'delegate_task'
  | 'create_min_viable_version';

export type SuggestionStatus = 'pending' | 'accepted' | 'dismissed';

export type TaskPriority = 'low' | 'medium' | 'high';

export interface ExecutionExplanation {
  summary_text: string;
  primary_bottleneck: BottleneckType;
  contributing_factors: BottleneckType[];
  evidence_refs: string[];
}

export interface AdaptationCandidate {
  id: string;
  candidate_kind: CandidateKind;
  target_ref: string | null;
  proposed_change: string;
  reason_summary: string;
  status: SuggestionStatus;
  created_at: string;
}

export interface TaskCandidate {
  id: string;
  text: string;
  priority: TaskPriority;
  reason_summary: string;
  status: SuggestionStatus;
  materialized_task_id: string | null;
  created_at: string;
}

export interface DailyReview {
  id: string;
  date: string;
  summary_text: string;
  primary_bottleneck: BottleneckType;
  contributing_factors: BottleneckType[];
  evidence_refs: string[];
  created_at: string;
}

export interface DailyReviewResponse {
  review: DailyReview;
  adaptation_candidates: AdaptationCandidate[];
  task_candidates: TaskCandidate[];
}

export interface GenerateDailyReviewResponse {
  execution_explanation: ExecutionExplanation;
  adaptation_candidates: AdaptationCandidate[];
  task_candidates: TaskCandidate[];
}

export interface TaskCandidateAcceptResponse {
  message: string;
  candidate: TaskCandidate;
  task_id: string;
  task_created: boolean;
}
