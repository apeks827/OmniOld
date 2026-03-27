<template>
  <div class="px-4 sm:px-6 py-6 pb-16 md:pb-6">
    <div class="mb-6">
      <h1 class="text-2xl font-semibold text-gray-900 dark:text-white">{{ t.calendar.title }}</h1>
      <p class="mt-2 text-sm sm:text-base text-gray-600 dark:text-gray-400">{{ t.calendar.subtitle }}</p>
    </div>

    <div v-if="deepLinkNotice" class="mb-4 rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
      {{ deepLinkNotice }}
    </div>

    <div
      v-if="pageNotice"
      class="mb-4 rounded-lg px-4 py-3 text-sm"
      :class="pageNotice.kind === 'success'
        ? 'border border-green-200 bg-green-50 text-green-800'
        : 'border border-amber-200 bg-amber-50 text-amber-800'"
    >
      {{ pageNotice.message }}
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div class="lg:col-span-2 space-y-6">
        <CalendarDayTimeline
          :loading="fetchLoading"
          :error="fetchError"
          :slots="calendarStore.slots"
          :selected-date="selectedDate"
          :selected-slot-id="calendarStore.currentSlot?.id"
          @select="selectSlot"
          @update:selected-date="selectedDate = $event"
        />

        <CalendarList
          :loading="fetchLoading"
          :error="fetchError"
          :slots="selectedDaySlots"
          :selected-slot-id="calendarStore.currentSlot?.id"
          @select="selectSlot"
        />
      </div>

      <div class="lg:col-span-1">
        <CalendarEditor @deleted="handleDeleted" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useCalendarStore } from '@/stores/calendar';
import { useLanguage } from '@/composables/useLanguage';
import CalendarList from '@/features/calendar/CalendarList.vue';
import CalendarEditor from '@/features/calendar/CalendarEditor.vue';
import CalendarDayTimeline from '@/features/calendar/CalendarDayTimeline.vue';

const calendarStore = useCalendarStore();
const route = useRoute();
const router = useRouter();
const { t } = useLanguage();

const selectedDate = ref(getTodayKey());
const pageNotice = ref<{ kind: 'success' | 'warning'; message: string } | null>(null);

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

const fetchLoading = computed(() => calendarStore.loading && calendarStore.activeOperation === 'fetch');
const fetchError = computed(() => calendarStore.activeOperation === 'fetch' ? calendarStore.error : null);
const selectedDaySlots = computed(() => {
  return calendarStore.slots;
});

const getDayRange = (dateKey: string) => {
  const [year, month, day] = dateKey.split('-').map(Number);
  const start = new Date(year, month - 1, day, 0, 0, 0, 0);
  const end = new Date(year, month - 1, day + 1, 0, 0, 0, 0);
  return { start: start.toISOString(), end: end.toISOString() };
};

const fetchSelectedDay = async () => {
  const { start, end } = getDayRange(selectedDate.value);
  await calendarStore.fetchSlots(start, end);
};

const selectSlot = async (slotId: string) => {
  pageNotice.value = null;
  await calendarStore.fetchSlotById(slotId);

  if (calendarStore.currentSlot) {
    selectedDate.value = toDateKey(calendarStore.currentSlot.start_time);
  }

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

const handleDeleted = ({ slotId, status }: { slotId: string; status: 'deleted' | 'not_found' }) => {
  pageNotice.value = {
    kind: status === 'deleted' ? 'success' : 'warning',
    message: status === 'deleted' ? t.value.calendar.eventDeleted : t.value.calendar.eventNotFound
  };

  if (route.query.slot === slotId) {
    router.replace({
      path: route.path,
      query: {
        ...Object.fromEntries(
          Object.entries(route.query).filter(([key]) => key !== 'slot')
        )
      }
    });
  }
};

const loadCalendarState = async () => {
  await fetchSelectedDay();

  if (deepLinkedSlotId.value) {
    await calendarStore.fetchSlotById(deepLinkedSlotId.value);
  }

  if (calendarStore.currentSlot) {
    selectedDate.value = toDateKey(calendarStore.currentSlot.start_time);
  }
};

watch(
  selectedDate,
  async () => {
    await fetchSelectedDay();
  }
);

watch(
  () => route.query.slot,
  async (slotId) => {
    if (typeof slotId === 'string' && slotId.length > 0 && calendarStore.currentSlot?.id !== slotId) {
      await calendarStore.fetchSlotById(slotId);

      if (calendarStore.currentSlot) {
        selectedDate.value = toDateKey(calendarStore.currentSlot.start_time);
      }
      return;
    }

    if (!slotId) {
      calendarStore.currentSlot = null;
    }
  }
);

watch(
  () => calendarStore.currentSlot?.start_time,
  (startTime) => {
    if (startTime) {
      selectedDate.value = toDateKey(startTime);
    }
  }
);

onMounted(async () => {
  await loadCalendarState();
});

function toDateKey(value: string) {
  const date = new Date(value);
  const year = date.getFullYear();
  const month = `${date.getMonth() + 1}`.padStart(2, '0');
  const day = `${date.getDate()}`.padStart(2, '0');
  return `${year}-${month}-${day}`;
}

function getTodayKey() {
  const date = new Date();
  const year = date.getFullYear();
  const month = `${date.getMonth() + 1}`.padStart(2, '0');
  const day = `${date.getDate()}`.padStart(2, '0');
  return `${year}-${month}-${day}`;
}
</script>
