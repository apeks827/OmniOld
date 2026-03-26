export type InboxItemStatus = 'captured' | 'enriching' | 'enriched' | 'materialized' | 'auto_materialized' | 'discarded' | 'failed';

export interface InboxItem {
  id: string;
  text: string;
  source: string;
  status: InboxItemStatus;
  task_draft_json: string | null;
  created_at: string;
  updated_at: string;
}

export interface InboxTaskDraft {
  title?: string;
  description?: string | null;
  priority?: 'low' | 'medium' | 'high' | 'urgent';
  due_date?: string | null;
  tags?: string[] | null;
  deadline_hint?: string | null;
  estimated_duration_minutes?: number | null;
}

export interface InboxDraftConfidence {
  score: number;
  dimensions?: Record<string, number>;
  can_auto_materialize?: boolean;
  reason?: string | null;
}

export interface EnrichedInboxTaskDraft {
  version?: string;
  task: InboxTaskDraft;
  confidence?: InboxDraftConfidence;
  metadata?: Record<string, unknown>;
}

export interface BulkDeleteRequest {
  item_ids: string[];
}

export interface BulkMaterializeRequest {
  item_ids: string[];
}

export interface BulkEnrichRequest {
  item_ids: string[];
}

export interface BulkOperationSummary {
  total: number;
  succeeded: number;
  failed: number;
}

export interface BulkDeleteResponse {
  deleted: string[];
  failed: Array<{ id: string; error: string }>;
  summary: BulkOperationSummary;
}

export interface BulkMaterializeResponse {
  materialized: Array<{ inbox_id: string; task_id: string }>;
  failed: Array<{ id: string; error: string }>;
  summary: BulkOperationSummary;
}

export interface BulkEnrichResponse {
  enriched: Array<{ id: string; task_draft_json: any; metadata: any }>;
  failed: Array<{ id: string; error: string }>;
  summary: BulkOperationSummary;
}
