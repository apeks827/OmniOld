<template>
  <div class="px-4 sm:px-6 py-6 pb-16 md:pb-6">
    <div class="mb-6">
      <h1 class="text-2xl font-semibold text-gray-900 dark:text-white">{{ t.calendar.title }}</h1>
      <p class="mt-2 text-sm sm:text-base text-gray-600 dark:text-gray-400">{{ t.calendar.subtitle }}</p>
    </div>

    <div v-if="deepLinkNotice" class="mb-4 rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
      {{ deepLinkNotice }}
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
import { computed, onMounted, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useCalendarStore } from '@/stores/calendar';
import { useLanguage } from '@/composables/useLanguage';
import CalendarList from '@/features/calendar/CalendarList.vue';
import CalendarEditor from '@/features/calendar/CalendarEditor.vue';

const calendarStore = useCalendarStore();
const route = useRoute();
const router = useRouter();
const { t } = useLanguage();

const deepLinkedSlotId = computed(() => {
  const slot = route.query.slot;
  return typeof slot === 'string' && slot.length > 0 ? slot : null;
});

const deepLinkNotice = computed(() => {
  if (!deepLinkedSlotId.value || !calendarStore.currentSlot || calendarStore.currentSlot.id !== deepLinkedSlotId.value) {
    return null;
  }

  return t.value.suggestions.calendarSlotOpened;
});

const selectSlot = async (slotId: string) => {
  await calendarStore.fetchSlotById(slotId);

  if (route.query.slot !== slotId) {
    router.replace({
      path: route.path,
      query: {
        ...route.query,
        slot: slotId
      }
    });
  }
};

const loadCalendarState = async () => {
  if (!calendarStore.hasSlots) {
    await calendarStore.fetchSlots();
  }

  if (deepLinkedSlotId.value) {
    await calendarStore.fetchSlotById(deepLinkedSlotId.value);
  }
};

watch(
  () => route.query.slot,
  async (slotId) => {
    if (typeof slotId === 'string' && slotId.length > 0 && calendarStore.currentSlot?.id !== slotId) {
      await calendarStore.fetchSlotById(slotId);
      return;
    }

    if (!slotId) {
      calendarStore.currentSlot = null;
    }
  }
);

onMounted(async () => {
  await loadCalendarState();
});
</script>
