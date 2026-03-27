<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <div class="px-6 py-4 border-b">
      <h2 class="text-lg font-medium text-gray-900">
        {{ currentSlot ? t.calendar.slotDetails : t.calendar.newSlot }}
      </h2>
    </div>

    <div v-if="!currentSlot" class="p-6 text-center text-gray-500">
      <svg class="mx-auto h-12 w-12 text-gray-400 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
      </svg>
      <p class="text-sm">{{ t.calendar.selectSlotToInspect }}</p>
    </div>

    <div v-else class="p-6 space-y-4">
      <div v-if="currentSlot.source === 'apple'" class="rounded-lg border border-purple-200 bg-purple-50 px-4 py-3 text-sm text-purple-800 flex items-start gap-2">
        <svg class="h-5 w-5 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
        </svg>
        <div>
          <div class="font-medium">{{ t.calendar.appleReadOnly }}</div>
          <div class="text-xs mt-1 opacity-90">{{ t.calendar.appleReadOnlyExplanation }}</div>
        </div>
      </div>

      <div v-if="calendarStore.error" class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
        {{ calendarStore.error.message }}
      </div>

      <div v-if="!isEditing" class="space-y-4">
        <div>
          <label class="block text-xs font-medium text-gray-500 uppercase tracking-wide mb-1">
            {{ t.calendar.titleLabel }}
          </label>
          <div class="text-base text-gray-900">{{ currentSlot.title }}</div>
        </div>

        <div v-if="currentSlot.description">
          <label class="block text-xs font-medium text-gray-500 uppercase tracking-wide mb-1">
            {{ t.calendar.descriptionLabel }}
          </label>
          <div class="text-sm text-gray-700 whitespace-pre-wrap">{{ currentSlot.description }}</div>
        </div>

        <div class="grid grid-cols-2 gap-4">
          <div>
            <label class="block text-xs font-medium text-gray-500 uppercase tracking-wide mb-1">
              {{ t.calendar.startTimeLabel }}
            </label>
            <div class="text-sm text-gray-900">{{ formatDateTime(currentSlot.start_time) }}</div>
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-500 uppercase tracking-wide mb-1">
              {{ t.calendar.endTimeLabel }}
            </label>
            <div class="text-sm text-gray-900">{{ formatDateTime(currentSlot.end_time) }}</div>
          </div>
        </div>

        <div v-if="currentSlot.location">
          <label class="block text-xs font-medium text-gray-500 uppercase tracking-wide mb-1">
            {{ t.calendar.locationLabel }}
          </label>
          <div class="text-sm text-gray-900">{{ currentSlot.location }}</div>
        </div>

        <div v-if="currentSlot.all_day" class="flex items-center gap-2 text-sm text-gray-700">
          <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
          </svg>
          <span>{{ t.calendar.allDayLabel }}</span>
        </div>

        <div v-if="currentSlot.sync_status && currentSlot.sync_status !== 'not_synced'" class="pt-2 border-t">
          <label class="block text-xs font-medium text-gray-500 uppercase tracking-wide mb-1">
            {{ t.calendar.syncStatus }}
          </label>
          <div class="text-sm text-gray-700">
            <span :class="{
              'text-green-700': currentSlot.sync_status === 'synced',
              'text-amber-700': currentSlot.sync_status === 'pending',
              'text-red-700': currentSlot.sync_status === 'failed'
            }">
              {{ currentSlot.sync_status }}
            </span>
          </div>
          <div v-if="currentSlot.sync_error" class="mt-1 text-xs text-red-600">
            {{ currentSlot.sync_error }}
          </div>
        </div>

        <div v-if="currentSlot.source !== 'apple'" class="flex flex-wrap items-center gap-3 pt-4 border-t">
          <button
            type="button"
            @click="startEditing"
            class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors disabled:cursor-not-allowed disabled:bg-blue-400"
            :disabled="isBusy"
          >
            {{ t.calendar.editButton }}
          </button>

          <button
            type="button"
            @click="handleDelete"
            class="px-4 py-2 border border-red-300 text-red-700 rounded-md hover:bg-red-50 transition-colors disabled:cursor-not-allowed disabled:opacity-60"
            :disabled="isBusy"
          >
            {{ deleteLabel }}
          </button>
        </div>
      </div>

      <form v-else class="space-y-4" @submit.prevent="handleSubmit">
        <div>
          <label for="title" class="block text-sm font-medium text-gray-700">
            {{ t.calendar.titleLabel }}
          </label>
          <input
            id="title"
            v-model="form.title"
            type="text"
            required
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
            :placeholder="t.calendar.titlePlaceholder"
            :disabled="isBusy"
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
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
            :placeholder="t.calendar.descriptionPlaceholder"
            :disabled="isBusy"
          />
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label for="start_time" class="block text-sm font-medium text-gray-700">
              {{ t.calendar.startTimeLabel }}
            </label>
            <input
              id="start_time"
              v-model="form.start_time"
              type="datetime-local"
              required
              class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
              :disabled="isBusy"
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
              class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
              :disabled="isBusy"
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
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
            :placeholder="t.calendar.locationPlaceholder"
            :disabled="isBusy"
          />
        </div>

        <div class="flex items-center">
          <input
            id="all_day"
            v-model="form.all_day"
            type="checkbox"
            class="h-4 w-4 text-blue-600 rounded border-gray-300 focus:ring-blue-500"
            :disabled="isBusy"
          />
          <label for="all_day" class="ml-2 block text-sm text-gray-700">
            {{ t.calendar.allDayLabel }}
          </label>
        </div>

        <div class="flex flex-wrap items-center gap-3 pt-4">
          <button
            type="submit"
            class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors disabled:cursor-not-allowed disabled:bg-blue-400"
            :disabled="isBusy"
          >
            {{ submitLabel }}
          </button>

          <button
            type="button"
            @click="cancelEditing"
            class="px-4 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 transition-colors disabled:cursor-not-allowed disabled:opacity-60"
            :disabled="isBusy"
          >
            {{ t.common.cancel }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, computed, watch, ref } from 'vue';
import { useCalendarStore } from '@/stores/calendar';
import { useLanguage } from '@/composables/useLanguage';
import type { CalendarSlotUpdate } from '@/types/calendar';

const emit = defineEmits<{
  deleted: [payload: { slotId: string; status: 'deleted' | 'not_found' }];
}>();

const calendarStore = useCalendarStore();
const { t, currentLanguage } = useLanguage();

const isEditing = ref(false);
const currentSlot = computed(() => calendarStore.currentSlot);
const isBusy = computed(() => calendarStore.loading);
const submitLabel = computed(() => {
  if (calendarStore.isSaving) {
    return `${t.value.calendar.updateButton}...`;
  }
  return t.value.calendar.updateButton;
});
const deleteLabel = computed(() => calendarStore.isDeleting ? `${t.value.calendar.deleteButton}...` : t.value.calendar.deleteButton);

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
    isEditing.value = false;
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

function startEditing() {
  isEditing.value = true;
  calendarStore.clearError();
}

function cancelEditing() {
  isEditing.value = false;
  calendarStore.clearError();
  if (currentSlot.value) {
    Object.assign(form, {
      title: currentSlot.value.title,
      description: currentSlot.value.description ?? '',
      start_time: toDateTimeLocal(currentSlot.value.start_time),
      end_time: toDateTimeLocal(currentSlot.value.end_time),
      location: currentSlot.value.location ?? '',
      all_day: currentSlot.value.all_day
    });
  }
}

function toDateTimeLocal(value: string): string {
  const date = new Date(value);
  const offset = date.getTimezoneOffset();
  const local = new Date(date.getTime() - offset * 60_000);
  return local.toISOString().slice(0, 16);
}

function normalizeDateTime(value: string): string {
  return new Date(value).toISOString();
}

function formatDateTime(value: string): string {
  const date = new Date(value);
  const locale = currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US';
  
  return date.toLocaleString(locale, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
}

function interpolate(template: string, variables: Record<string, string>) {
  return Object.entries(variables).reduce(
    (result, [key, value]) => result.replaceAll(`{${key}}`, value),
    template
  );
}

async function handleSubmit() {
  if (!currentSlot.value) {
    return;
  }

  calendarStore.clearError();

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
    isEditing.value = false;
  }
}

async function handleDelete() {
  if (!currentSlot.value) {
    return;
  }

  calendarStore.clearError();

  const title = currentSlot.value.title || (currentLanguage.value === 'ru' ? 'Без названия' : 'Untitled');
  const confirmationMessage = interpolate(t.value.calendar.confirmDelete, { title });

  if (!window.confirm(confirmationMessage)) {
    return;
  }

  const slotId = currentSlot.value.id;
  const deleted = await calendarStore.deleteSlot(slotId);

  if (deleted) {
    emit('deleted', { slotId, status: 'deleted' });
    return;
  }

  if (calendarStore.error?.code === 'not_found') {
    calendarStore.removeSlotLocally(slotId);
    calendarStore.clearError();
    emit('deleted', { slotId, status: 'not_found' });
  }
}
</script>
