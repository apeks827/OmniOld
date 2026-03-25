<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <div class="px-6 py-4 border-b">
      <h2 class="text-lg font-medium text-gray-900">{{ t.calendar.title }}</h2>
    </div>

    <div v-if="loading" class="p-8 flex flex-col items-center justify-center text-gray-500">
      <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mb-4"></div>
      <p>{{ t.calendar.loading }}</p>
    </div>

    <div v-else-if="error" class="p-6">
      <div class="bg-red-50 border border-red-200 rounded-lg p-6 flex flex-col items-center text-center">
        <svg class="h-8 w-8 text-red-500 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <p class="text-red-700 font-medium">{{ error.message }}</p>
      </div>
    </div>

    <div v-else-if="slots.length === 0" class="p-8 flex flex-col items-center justify-center text-center">
      <div class="bg-gray-50 rounded-full p-4 mb-4">
        <svg class="h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
        </svg>
      </div>
      <h3 class="text-lg font-medium text-gray-900 mb-1">{{ t.calendar.emptyTitle }}</h3>
      <p class="text-gray-500 max-w-sm mb-6">{{ t.calendar.emptyDescription }}</p>
    </div>

    <div v-else class="divide-y divide-gray-200">
      <button
        v-for="slot in slots"
        :key="slot.id"
        type="button"
        class="w-full px-6 py-4 text-left transition-colors"
        :class="slot.id === selectedSlotId ? 'bg-blue-50 hover:bg-blue-100' : 'hover:bg-gray-50'"
        @click="$emit('select', slot.id)"
      >
        <div class="flex items-start justify-between gap-4">
          <div class="min-w-0 flex-1">
            <div class="flex items-center gap-2">
              <h3 class="text-sm font-medium text-gray-900 truncate">{{ slot.title }}</h3>
              <span
                v-if="slot.all_day"
                class="inline-flex items-center rounded bg-purple-100 px-2 py-0.5 text-xs font-medium text-purple-700"
              >
                {{ t.calendar.allDayLabel }}
              </span>
            </div>

            <p v-if="slot.description" class="mt-1 text-sm text-gray-600 line-clamp-2">
              {{ slot.description }}
            </p>

            <div class="mt-2 flex flex-wrap items-center gap-3 text-xs text-gray-500">
              <span>{{ formatDateTime(slot.start_time) }}</span>
              <span>→</span>
              <span>{{ formatDateTime(slot.end_time) }}</span>
              <span v-if="slot.location">• {{ slot.location }}</span>
            </div>
          </div>
        </div>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useLanguage } from '@/composables/useLanguage';
import type { ApiError } from '@/types/api';
import type { CalendarSlot } from '@/types/calendar';

const { t, currentLanguage } = useLanguage();

defineProps<{
  loading: boolean;
  error: ApiError | null;
  slots: CalendarSlot[];
  selectedSlotId?: string | null;
}>();

defineEmits<{
  select: [slotId: string];
}>();

function formatDateTime(value: string): string {
  const date = new Date(value);
  return date.toLocaleString(currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
}
</script>
