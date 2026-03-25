import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { calendarApi } from '@/api/calendar';
import type { CalendarSlot, CalendarSlotCreate, CalendarSlotUpdate } from '@/types/calendar';
import type { ApiError } from '@/types/api';

type CalendarOperation = 'fetch' | 'save' | 'delete' | 'drag' | null;

export const useCalendarStore = defineStore('calendar', () => {
  const loading = ref(false);
  const error = ref<ApiError | null>(null);
  const slots = ref<CalendarSlot[]>([]);
  const currentSlot = ref<CalendarSlot | null>(null);
  const total = ref(0);
  const activeOperation = ref<CalendarOperation>(null);

  const upcomingSlots = computed(() => {
    const now = new Date().toISOString();
    return slots.value.filter(slot => slot.start_time >= now).slice(0, 5);
  });

  const hasSlots = computed(() => slots.value.length > 0);
  const isSaving = computed(() => loading.value && activeOperation.value === 'save');
  const isDeleting = computed(() => loading.value && activeOperation.value === 'delete');
  const isDragUpdating = computed(() => loading.value && activeOperation.value === 'drag');

  const sortSlots = () => {
    slots.value = [...slots.value].sort((a, b) => a.start_time.localeCompare(b.start_time));
  };

  const replaceSlotInList = (slotId: string, slot: CalendarSlot) => {
    const index = slots.value.findIndex(s => s.id === slotId);
    if (index !== -1) {
      slots.value[index] = slot;
      sortSlots();
    }
  };

  const fetchSlots = async (startDate?: string, endDate?: string, limit = 100, offset = 0) => {
    loading.value = true;
    activeOperation.value = 'fetch';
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
        sortSlots();
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to fetch calendar slots',
        details: {}
      };
    } finally {
      loading.value = false;
      activeOperation.value = null;
    }
  };

  const fetchSlotById = async (slotId: string) => {
    loading.value = true;
    activeOperation.value = 'fetch';
    error.value = null;

    try {
      const { data, error: apiError } = await calendarApi.getSlot(slotId);

      if (apiError) {
        error.value = apiError;
        return;
      }

      if (data) {
        currentSlot.value = data;
        replaceSlotInList(slotId, data);
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to fetch calendar slot',
        details: {}
      };
    } finally {
      loading.value = false;
      activeOperation.value = null;
    }
  };

  const createSlot = async (slotData: CalendarSlotCreate) => {
    loading.value = true;
    activeOperation.value = 'save';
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
        sortSlots();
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
      activeOperation.value = null;
    }

    return null;
  };

  const updateSlot = async (slotId: string, slotData: Partial<CalendarSlotUpdate>, operation: 'save' | 'drag' = 'save') => {
    loading.value = true;
    activeOperation.value = operation;
    error.value = null;

    try {
      const { data, error: apiError } = await calendarApi.updateSlot(slotId, slotData);

      if (apiError) {
        error.value = apiError;
        return null;
      }

      if (data) {
        replaceSlotInList(slotId, data);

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
      activeOperation.value = null;
    }

    return null;
  };

  const applyOptimisticSlotUpdate = (slotId: string, slotPatch: Partial<CalendarSlot>) => {
    const existing = slots.value.find(slot => slot.id === slotId);
    if (!existing) {
      return null;
    }

    const previousSlot = { ...existing };
    const nextSlot = { ...existing, ...slotPatch };
    replaceSlotInList(slotId, nextSlot);

    if (currentSlot.value?.id === slotId) {
      currentSlot.value = { ...currentSlot.value, ...slotPatch };
    }

    return previousSlot;
  };

  const restoreSlot = (slot: CalendarSlot) => {
    replaceSlotInList(slot.id, slot);

    if (currentSlot.value?.id === slot.id) {
      currentSlot.value = slot;
    }
  };

  const deleteSlot = async (slotId: string) => {
    loading.value = true;
    activeOperation.value = 'delete';
    error.value = null;

    try {
      const { success, error: apiError } = await calendarApi.deleteSlot(slotId);

      if (apiError) {
        error.value = apiError;
        return false;
      }

      if (success) {
        slots.value = slots.value.filter(s => s.id !== slotId);
        total.value = Math.max(0, total.value - 1);

        if (currentSlot.value?.id === slotId) {
          currentSlot.value = null;
        }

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
      activeOperation.value = null;
    }

    return false;
  };

  const removeSlotLocally = (slotId: string) => {
    slots.value = slots.value.filter(slot => slot.id !== slotId);
    total.value = Math.max(0, total.value - 1);

    if (currentSlot.value?.id === slotId) {
      currentSlot.value = null;
    }
  };

  const clearError = () => {
    error.value = null;
  };

  const reset = () => {
    loading.value = false;
    error.value = null;
    slots.value = [];
    currentSlot.value = null;
    total.value = 0;
    activeOperation.value = null;
  };

  return {
    loading,
    error,
    slots,
    currentSlot,
    total,
    activeOperation,

    upcomingSlots,
    hasSlots,
    isSaving,
    isDeleting,
    isDragUpdating,

    fetchSlots,
    fetchSlotById,
    createSlot,
    updateSlot,
    applyOptimisticSlotUpdate,
    restoreSlot,
    deleteSlot,
    removeSlotLocally,
    clearError,
    reset
  };
});
