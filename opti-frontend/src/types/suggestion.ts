export type SuggestionType = 'task' | 'calendar_slot' | 'priority_recommendation' | 'deadline_reminder';
export type SuggestionStatus = 'pending' | 'accepted' | 'rejected';
export type SuggestionPriority = 'low' | 'medium' | 'high' | 'urgent';

export interface Suggestion {
  id: string;
  type: SuggestionType;
  title: string;
  description: string | null;
  priority: SuggestionPriority;
  source_data: Record<string, any> | null;
  status: SuggestionStatus;
  created_at: string;
  updated_at: string;
}

export interface SuggestionCreate {
  type: SuggestionType;
  title: string;
  description?: string;
  priority?: SuggestionPriority;
  source_data?: Record<string, any>;
  status?: SuggestionStatus;
}

export interface SuggestionUpdate {
  title?: string;
  description?: string;
  priority?: SuggestionPriority;
  status?: SuggestionStatus;
}

export interface SuggestionListResponse {
  suggestions: Suggestion[];
  total: number;
  limit: number;
  offset: number;
}
