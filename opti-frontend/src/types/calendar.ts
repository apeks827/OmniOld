/**
 * Calendar slot model
 */
export interface CalendarSlot {
  id: string;
  title: string;
  description: string | null;
  start_time: string;
  end_time: string;
  location: string | null;
  all_day: boolean;
  created_at: string;
  updated_at: string;
  source?: string;
  read_only?: boolean;
  sync_status?: string | null;
  sync_error?: string | null;
}

/**
 * Schema for creating a new calendar slot
 */
export interface CalendarSlotCreate {
  title: string;
  description?: string | null;
  start_time: string;
  end_time: string;
  location?: string | null;
  all_day?: boolean;
}

/**
 * Schema for updating a calendar slot
 */
export interface CalendarSlotUpdate {
  title?: string;
  description?: string | null;
  start_time?: string;
  end_time?: string;
  location?: string | null;
  all_day?: boolean;
}

/**
 * Schema for calendar slot response
 */
export interface CalendarSlotResponse extends CalendarSlot {
  // Same as CalendarSlot interface
}

/**
 * Schema for list of calendar slots response
 */
export interface CalendarSlotListResponse {
  slots: CalendarSlotResponse[];
  total: number;
  limit: number;
  offset: number;
}