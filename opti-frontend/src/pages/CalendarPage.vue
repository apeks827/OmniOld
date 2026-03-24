<template>
  <div class="px-6 py-8">
    <div class="mb-8">
      <h1 class="text-2xl font-semibold text-gray-900">Calendar</h1>
      <p class="mt-2 text-gray-600">Manage your schedule and appointments</p>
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

      <div>
        <CalendarEditor />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue';
import { useCalendarStore } from '@/stores/calendar';
import CalendarList from '@/features/calendar/CalendarList.vue';
import CalendarEditor from '@/features/calendar/CalendarEditor.vue';

const calendarStore = useCalendarStore();

const selectSlot = async (slotId: string) => {
  await calendarStore.fetchSlotById(slotId);
};

onMounted(() => {
  if (!calendarStore.hasSlots) {
    calendarStore.fetchSlots();
  }
});
</script>