<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <div class="px-6 py-4 border-b">
      <h2 class="text-lg font-medium text-gray-900">Calendar Slots</h2>
    </div>

    <div v-if="loading" class="p-6 text-center text-gray-500">
      Loading calendar slots...
    </div>

    <div v-else-if="error" class="p-6 text-center text-red-600">
      {{ error.message }}
    </div>

    <div v-else-if="slots.length === 0" class="p-6 text-center text-gray-500">
      No calendar slots yet. Create your first slot.
    </div>

    <div v-else class="divide-y divide-gray-200">
      <button
        v-for="slot in slots"
        :key="slot.id"
        type="button"
        class="w-full px-6 py-4 text-left hover:bg-gray-50 transition-colors"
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
                All day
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
import type { ApiError } from '@/types/api';
import type { CalendarSlot } from '@/types/calendar';

defineProps<{
  loading: boolean;
  error: ApiError | null;
  slots: CalendarSlot[];
}>();

defineEmits<{
  select: [slotId: string];
}>();

function formatDateTime(value: string): string {
  const date = new Date(value);
  return date.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
}
</script>