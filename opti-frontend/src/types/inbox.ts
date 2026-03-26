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
