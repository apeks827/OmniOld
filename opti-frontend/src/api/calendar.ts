import type { ApiError } from '@/types/api';
import type { CalendarSlot, CalendarSlotCreate, CalendarSlotUpdate, CalendarSlotListResponse, CalendarSlotResponse } from '@/types/calendar';
import apiClient, { toApiError } from '@/api/client';

/**
 * Typed calendar API client
 */
export const calendarApi = {
  /**
   * Get list of calendar slots
   */
  async listSlots(
    startDate?: string,
    endDate?: string,
    limit = 100,
    offset = 0
  ): Promise<{ data: CalendarSlotListResponse | null; error: ApiError | null }> {
    try {
      const params = new URLSearchParams();
      if (startDate) params.append('start_date', startDate);
      if (endDate) params.append('end_date', endDate);
      params.append('limit', limit.toString());
      params.append('offset', offset.toString());

      const response = await apiClient.get<CalendarSlotListResponse>(`/api/v1/calendar/slots?${params.toString()}`);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Get a single calendar slot by ID
   */
  async getSlot(slotId: string): Promise<{ data: CalendarSlot | null; error: ApiError | null }> {
    try {
      const response = await apiClient.get<CalendarSlot>(`/api/v1/calendar/slots/${slotId}`);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Create a new calendar slot
   */
  async createSlot(slotData: CalendarSlotCreate): Promise<{ data: CalendarSlot | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<CalendarSlot>('/api/v1/calendar/slots', slotData);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Update an existing calendar slot
   */
  async updateSlot(slotId: string, slotData: Partial<CalendarSlotUpdate>): Promise<{ data: CalendarSlot | null; error: ApiError | null }> {
    try {
      const response = await apiClient.patch<CalendarSlot>(`/api/v1/calendar/slots/${slotId}`, slotData);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Delete a calendar slot
   */
  async deleteSlot(slotId: string): Promise<{ success: boolean; error: ApiError | null }> {
    try {
      await apiClient.delete(`/api/v1/calendar/slots/${slotId}`);
      return { success: true, error: null };
    } catch (error) {
      return { success: false, error: toApiError(error) };
    }
  }
};