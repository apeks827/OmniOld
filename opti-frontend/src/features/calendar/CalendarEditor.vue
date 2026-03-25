<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <div class="px-6 py-4 border-b">
      <h2 class="text-lg font-medium text-gray-900">
        {{ isEditing ? t.calendar.editSlot : t.calendar.newSlot }}
      </h2>
    </div>

    <form class="p-6 space-y-4" @submit.prevent="handleSubmit">
      <div>
        <label for="title" class="block text-sm font-medium text-gray-700">
          {{ t.calendar.titleLabel }}
        </label>
        <input
          id="title"
          v-model="form.title"
          type="text"
          required
          class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          :placeholder="t.calendar.titlePlaceholder"
        />
      </div>

      <div>
        <label for="description" class="block text-sm font-medium text-gray-700">
          {{ t.calendar.descriptionLabel }}
        </label>
        <textarea
          id="description"
          v-model="form.description"
          rows="3"
          class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          :placeholder="t.calendar.descriptionPlaceholder"
        />
      </div>

      <div class="grid grid-cols-2 gap-4">
        <div>
          <label for="start_time" class="block text-sm font-medium text-gray-700">
            {{ t.calendar.startTimeLabel }}
          </label>
          <input
            id="start_time"
            v-model="form.start_time"
            type="datetime-local"
            required
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          />
        </div>

        <div>
          <label for="end_time" class="block text-sm font-medium text-gray-700">
            {{ t.calendar.endTimeLabel }}
          </label>
          <input
            id="end_time"
            v-model="form.end_time"
            type="datetime-local"
            required
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          />
        </div>
      </div>

      <div>
        <label for="location" class="block text-sm font-medium text-gray-700">
          {{ t.calendar.locationLabel }}
        </label>
        <input
          id="location"
          v-model="form.location"
          type="text"
          class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          :placeholder="t.calendar.locationPlaceholder"
        />
      </div>

      <div class="flex items-center">
        <input
          id="all_day"
          v-model="form.all_day"
          type="checkbox"
          class="h-4 w-4 text-blue-600 rounded border-gray-300 focus:ring-blue-500"
        />
        <label for="all_day" class="ml-2 block text-sm text-gray-700">
          {{ t.calendar.allDayLabel }}
        </label>
      </div>

      <div class="flex items-center gap-3 pt-4">
        <button
          type="submit"
          class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
          :disabled="loading"
        >
          {{ isEditing ? t.calendar.updateButton : t.calendar.createButton }}
        </button>

        <button
          v-if="isEditing"
          type="button"
          @click="resetForm"
          class="px-4 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 transition-colors"
        >
          {{ t.common.cancel }}
        </button>
      </div>
    </form>
  </div>
</template>

<script setup lang="ts">
import { reactive, computed, watch } from 'vue';
import { useCalendarStore } from '@/stores/calendar';
import { useLanguage } from '@/composables/useLanguage';
import type { CalendarSlotCreate, CalendarSlotUpdate } from '@/types/calendar';

const calendarStore = useCalendarStore();
const { t } = useLanguage();

const loading = computed(() => calendarStore.loading);
const currentSlot = computed(() => calendarStore.currentSlot);
const isEditing = computed(() => !!currentSlot.value);

const getInitialForm = () => ({
  title: '',
  description: '',
  start_time: '',
  end_time: '',
  location: '',
  all_day: false
});

const form = reactive(getInitialForm());

watch(
  currentSlot,
  (slot) => {
    if (slot) {
      Object.assign(form, {
        title: slot.title,
        description: slot.description ?? '',
        start_time: toDateTimeLocal(slot.start_time),
        end_time: toDateTimeLocal(slot.end_time),
        location: slot.location ?? '',
        all_day: slot.all_day
      });
    } else {
      Object.assign(form, getInitialForm());
    }
  },
  { immediate: true }
);

function toDateTimeLocal(value: string): string {
  const date = new Date(value);
  const offset = date.getTimezoneOffset();
  const local = new Date(date.getTime() - offset * 60_000);
  return local.toISOString().slice(0, 16);
}

function normalizeDateTime(value: string): string {
  return new Date(value).toISOString();
}

async function handleSubmit() {
  if (isEditing.value && currentSlot.value) {
    const payload: Partial<CalendarSlotUpdate> = {
      title: form.title.trim(),
      description: form.description.trim() || null,
      start_time: normalizeDateTime(form.start_time),
      end_time: normalizeDateTime(form.end_time),
      location: form.location.trim() || null,
      all_day: form.all_day
    };

    const updated = await calendarStore.updateSlot(currentSlot.value.id, payload);
    if (updated) {
      calendarStore.currentSlot = updated;
    }
    return;
  }

  const payload: CalendarSlotCreate = {
    title: form.title.trim(),
    description: form.description.trim() || null,
    start_time: normalizeDateTime(form.start_time),
    end_time: normalizeDateTime(form.end_time),
    location: form.location.trim() || null,
    all_day: form.all_day
  };

  const created = await calendarStore.createSlot(payload);
  if (created) {
    calendarStore.currentSlot = created;
    Object.assign(form, getInitialForm());
  }
}

function resetForm() {
  calendarStore.currentSlot = null;
}
</script>