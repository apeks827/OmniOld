<template>
  <div class="px-4 sm:px-6 py-6 pb-16 md:pb-6">
    <div class="mb-6">
      <h1 class="text-2xl font-semibold text-gray-900 dark:text-white">{{ t.calendar.title }}</h1>
      <p class="mt-2 text-sm sm:text-base text-gray-600 dark:text-gray-400">{{ t.calendar.subtitle }}</p>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div class="lg:col-span-2">
        <CalendarList
          :loading="calendarStore.loading"
          :error="calendarStore.error"
          :slots="calendarStore.slots"
          @select="selectSlot"
        />
      </div>

      <div class="lg:col-span-1">
        <CalendarEditor />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue';
import { useCalendarStore } from '@/stores/calendar';
import { useLanguage } from '@/composables/useLanguage';
import CalendarList from '@/features/calendar/CalendarList.vue';
import CalendarEditor from '@/features/calendar/CalendarEditor.vue';

const calendarStore = useCalendarStore();
const { t } = useLanguage();

const selectSlot = async (slotId: string) => {
  await calendarStore.fetchSlotById(slotId);
};

onMounted(() => {
  if (!calendarStore.hasSlots) {
    calendarStore.fetchSlots();
  }
});
</script>