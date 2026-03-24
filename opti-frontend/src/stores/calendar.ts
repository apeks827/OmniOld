import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { calendarApi } from '@/api/calendar';
import type { CalendarSlot, CalendarSlotCreate, CalendarSlotUpdate } from '@/types/calendar';
import type { ApiError } from '@/types/api';

export const useCalendarStore = defineStore('calendar', () => {
  // State
  const loading = ref(false);
  const error = ref<ApiError | null>(null);
  const slots = ref<CalendarSlot[]>([]);
  const currentSlot = ref<CalendarSlot | null>(null);
  const total = ref(0);

  // Computed
  const upcomingSlots = computed(() => {
    const now = new Date().toISOString();
    return slots.value.filter(slot => slot.start_time >= now).slice(0, 5);
  });
  
  const hasSlots = computed(() => slots.value.length > 0);

  // Actions
  const fetchSlots = async (startDate?: string, endDate?: string, limit = 100, offset = 0) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await calendarApi.listSlots(startDate, endDate, limit, offset);
      
      if (apiError) {
        error.value = apiError;
        return;
      }

      if (data) {
        slots.value = data.slots;
        total.value = data.total;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to fetch calendar slots',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const fetchSlotById = async (slotId: string) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await calendarApi.getSlot(slotId);
      
      if (apiError) {
        error.value = apiError;
        return;
      }

      if (data) {
        currentSlot.value = data;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to fetch calendar slot',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const createSlot = async (slotData: CalendarSlotCreate) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await calendarApi.createSlot(slotData);
      
      if (apiError) {
        error.value = apiError;
        return null;
      }

      if (data) {
        slots.value.unshift(data);
        total.value += 1;
        return data;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to create calendar slot',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const updateSlot = async (slotId: string, slotData: Partial<CalendarSlotUpdate>) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await calendarApi.updateSlot(slotId, slotData);
      
      if (apiError) {
        error.value = apiError;
        return null;
      }

      if (data) {
        // Update the slot in the list
        const index = slots.value.findIndex(s => s.id === slotId);
        if (index !== -1) {
          slots.value[index] = data;
        }
        
        // Update current slot if it's the same
        if (currentSlot.value && currentSlot.value.id === slotId) {
          currentSlot.value = data;
        }
        
        return data;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to update calendar slot',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const deleteSlot = async (slotId: string) => {
    loading.value = true;
    error.value = null;

    try {
      const { success, error: apiError } = await calendarApi.deleteSlot(slotId);
      
      if (apiError) {
        error.value = apiError;
        return false;
      }

      if (success) {
        // Remove the slot from the list
        slots.value = slots.value.filter(s => s.id !== slotId);
        total.value -= 1;
        return true;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to delete calendar slot',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  // Reset error
  const clearError = () => {
    error.value = null;
  };

  // Reset store
  const reset = () => {
    loading.value = false;
    error.value = null;
    slots.value = [];
    currentSlot.value = null;
    total.value = 0;
  };

  return {
    // State
    loading,
    error,
    slots,
    currentSlot,
    total,

    // Computed
    upcomingSlots,
    hasSlots,

    // Actions
    fetchSlots,
    fetchSlotById,
    createSlot,
    updateSlot,
    deleteSlot,
    clearError,
    reset
  };
});