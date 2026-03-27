<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <div class="px-6 py-4 border-b space-y-4">
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 class="text-lg font-medium text-gray-900">{{ t.calendar.timeline }}</h2>
          <p class="text-sm text-gray-500">{{ formattedSelectedDate }}</p>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <button
            type="button"
            class="inline-flex items-center rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
            @click="shiftDate(-1)"
          >
            {{ t.calendar.previousDay }}
          </button>
          <button
            type="button"
            class="inline-flex items-center rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
            @click="goToToday"
          >
            {{ t.calendar.today }}
          </button>
          <button
            type="button"
            class="inline-flex items-center rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
            @click="shiftDate(1)"
          >
            {{ t.calendar.nextDay }}
          </button>
          <input
            :value="selectedDate"
            type="date"
            class="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-700"
            @input="handleDateInput"
          />
        </div>
      </div>

      <div class="rounded-lg bg-gray-50 px-4 py-3 text-sm text-gray-600 space-y-2">
        <div class="flex items-center justify-between">
          <span class="font-medium">{{ t.calendar.sources }}</span>
          <div class="flex items-center gap-3 text-xs">
            <span class="flex items-center gap-1">
              <span class="inline-block w-3 h-3 rounded bg-blue-500"></span>
              <span>Opti ({{ optiSlotsCount }})</span>
            </span>
            <span class="flex items-center gap-1">
              <span class="inline-block w-3 h-3 rounded bg-purple-500"></span>
              <span>Apple ({{ appleSlotsCount }})</span>
            </span>
          </div>
        </div>
      </div>
    </div>

    <div v-if="actionError" class="px-6 pt-4">
      <div class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
        {{ actionError }}
      </div>
    </div>

    <div v-if="dragOverlapWarning" class="px-6 pt-4">
      <div class="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
        {{ dragOverlapWarning }}
      </div>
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

    <div v-else class="p-6 space-y-6">
      <section class="space-y-3">
        <div class="flex items-center justify-between gap-3">
          <h3 class="text-sm font-semibold uppercase tracking-wide text-gray-500">
            {{ t.calendar.allDayEvents }}
          </h3>
          <span class="text-xs text-gray-400">{{ allDaySlots.length }}</span>
        </div>

        <div v-if="allDaySlots.length > 0" class="flex flex-wrap gap-2">
          <button
            v-for="slot in allDaySlots"
            :key="slot.id"
            type="button"
            class="inline-flex items-center gap-2 rounded-full border px-3 py-2 text-sm transition-colors cursor-pointer"
            :class="[
              slot.id === selectedSlotId
                ? 'border-blue-300 bg-blue-50 text-blue-700'
                : slot.source === 'apple'
                ? 'border-purple-200 bg-purple-50 text-purple-700 hover:bg-purple-100'
                : 'border-blue-200 bg-blue-50 text-blue-700 hover:bg-blue-100'
            ]"
            :title="slot.source === 'apple' ? t.calendar.appleReadOnly : ''"
            @click="$emit('select', slot.id)"
          >
            <span class="truncate max-w-[16rem]">{{ slot.title }}</span>
            <span v-if="slot.location" class="text-xs opacity-75">• {{ slot.location }}</span>
            <span v-if="slot.source === 'apple'" class="text-xs opacity-60">(Apple)</span>
          </button>
        </div>

        <div v-else class="rounded-lg border border-dashed border-gray-200 px-4 py-3 text-sm text-gray-500">
          —
        </div>
      </section>

      <section v-if="timedLayouts.length === 0 && allDaySlots.length === 0" class="rounded-lg border border-dashed border-gray-200 bg-gray-50 px-6 py-12 text-center text-gray-500">
        {{ t.calendar.noEventsToday }}
      </section>

      <section v-else class="space-y-3">
        <div class="flex items-center justify-between gap-3">
          <h3 class="text-sm font-semibold uppercase tracking-wide text-gray-500">
            {{ t.calendar.timeline }}
          </h3>
          <span class="text-xs text-gray-400">24h</span>
        </div>

        <div class="rounded-xl border border-gray-200 overflow-hidden">
          <div class="h-[720px] overflow-y-auto bg-white">
            <div class="relative min-h-[1152px]">
              <div
                v-for="hour in hours"
                :key="hour"
                class="absolute inset-x-0 border-t border-gray-100"
                :style="{ top: `${hour * HOUR_HEIGHT}px` }"
              >
                <div class="absolute left-0 top-0 w-16 -translate-y-1/2 px-3 text-xs font-medium text-gray-400 bg-white">
                  {{ formatHourLabel(hour) }}
                </div>
                <div class="ml-16 h-px bg-gray-100"></div>
              </div>

              <div
                v-if="dragPreviewTop !== null"
                class="absolute left-16 right-3 z-20 border-t-2 border-blue-400"
                :style="{ top: `${dragPreviewTop}px` }"
              >
                <span class="absolute -top-5 right-0 rounded bg-blue-600 px-2 py-0.5 text-[11px] font-medium text-white">
                  {{ dragPreviewLabel }}
                </span>
              </div>

              <div class="absolute inset-y-0 left-16 right-3">
                <button
                  v-for="layout in timedLayouts"
                  :key="layout.id"
                  :data-testid="`timeline-card-${layout.id}`"
                  type="button"
                  class="absolute rounded-lg border px-3 py-2 text-left shadow-sm transition-all"
                  :class="getCardClasses(layout)"
                  :style="getCardStyle(layout)"
                  @mousedown="handleCardMouseDown($event, layout)"
                  @mousemove="handleCardMouseMove($event, layout)"
                  @mouseleave="handleCardMouseLeave(layout)"
                >
                  <div class="flex items-start justify-between gap-2">
                    <div class="min-w-0">
                      <div class="flex items-center gap-2">
                        <div class="text-sm font-semibold truncate">{{ layout.title }}</div>
                        <span v-if="layout.source === 'apple'" class="shrink-0 text-[10px] font-medium px-1.5 py-0.5 rounded bg-purple-200 text-purple-700">
                          Apple
                        </span>
                      </div>
                      <div class="mt-1 text-xs opacity-80">
                        {{ formatTimeRange(layout.start_time, layout.end_time) }}
                      </div>
                    </div>
                    <span class="shrink-0 text-[11px] font-medium opacity-70">
                      {{ durationLabel(layout.durationMinutes) }}
                    </span>
                  </div>
                  <div v-if="layout.location" class="mt-2 truncate text-xs opacity-75">
                    {{ layout.location }}
                  </div>
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue';
import { useLanguage } from '@/composables/useLanguage';
import { useCalendarStore } from '@/stores/calendar';
import type { ApiError } from '@/types/api';
import type { CalendarSlot } from '@/types/calendar';
import { findOverlappingRangeIds, getDragTarget, getResizeTarget } from './timelineDrag';

interface TimelineLayout extends CalendarSlot {
  startMinutes: number;
  endMinutes: number;
  top: number;
  height: number;
  columnIndex: number;
  columnsCount: number;
  durationMinutes: number;
}

const props = defineProps<{
  loading: boolean;
  error: ApiError | null;
  slots: CalendarSlot[];
  selectedDate: string;
  selectedSlotId?: string | null;
}>();

const emit = defineEmits<{
  select: [slotId: string];
  'update:selectedDate': [date: string];
}>();

const HOUR_HEIGHT = 48;
const PX_PER_MINUTE = HOUR_HEIGHT / 60;
const DAY_MINUTES = 24 * 60;
const SNAP_MINUTES = 15;

const calendarStore = useCalendarStore();
const { t, currentLanguage } = useLanguage();

const actionError = ref<string | null>(null);
const dragOverlapWarning = ref<string | null>(null);
const draggingSlotId = ref<string | null>(null);
const dragPreviewTop = ref<number | null>(null);
const dragPreviewLabel = ref('');
const dragPointerStartY = ref(0);
const dragOriginalStartMinutes = ref(0);
const dragCurrentStartMinutes = ref(0);
const dragDurationMinutes = ref(0);
const dragMoved = ref(false);
const dragOutsideDay = ref(false);
const overlappingSlotIds = ref<string[]>([]);

const resizingSlotId = ref<string | null>(null);
const resizePointerStartY = ref(0);
const resizeOriginalEndMinutes = ref(0);
const resizeCurrentEndMinutes = ref(0);
const resizeMoved = ref(false);
const resizeOutsideDay = ref(false);
const hoverSlotId = ref<string | null>(null);
const hoverIsResizeZone = ref(false);

const hours = Array.from({ length: 24 }, (_, index) => index);

const selectedDaySlots = computed(() => {
  return props.slots.filter(slot => isSlotOverlappingDay(slot, props.selectedDate));
});

const optiSlotsCount = computed(() => {
  return selectedDaySlots.value.filter(slot => slot.source !== 'apple').length;
});

const appleSlotsCount = computed(() => {
  return selectedDaySlots.value.filter(slot => slot.source === 'apple').length;
});

const allDaySlots = computed(() => selectedDaySlots.value.filter(slot => slot.all_day));

const timedLayouts = computed<TimelineLayout[]>(() => {
  const dayBounds = getDayBounds(props.selectedDate);

  const timedSlots = selectedDaySlots.value
    .filter(slot => !slot.all_day)
    .map(slot => {
      const slotStart = new Date(slot.start_time);
      const slotEnd = new Date(slot.end_time);

      const actualStart = new Date(Math.max(slotStart.getTime(), dayBounds.start.getTime()));
      const actualEnd = new Date(Math.min(slotEnd.getTime(), dayBounds.end.getTime()));

      const startMinutes = clampMinutes(getMinutesFromDayStart(actualStart, dayBounds.start));
      const endMinutes = clampMinutes(Math.max(startMinutes + 15, getMinutesFromDayStart(actualEnd, dayBounds.start)));
      const durationMinutes = Math.max(15, endMinutes - startMinutes);

      return {
        ...slot,
        startMinutes,
        endMinutes: startMinutes + durationMinutes,
        top: startMinutes * PX_PER_MINUTE,
        height: Math.max(durationMinutes * PX_PER_MINUTE, 48),
        columnIndex: 0,
        columnsCount: 1,
        durationMinutes
      };
    })
    .sort((a, b) => a.startMinutes - b.startMinutes || a.endMinutes - b.endMinutes);

  const laidOut: TimelineLayout[] = [];
  let currentGroup: TimelineLayout[] = [];
  let currentGroupEnd = -1;

  for (const slot of timedSlots) {
    if (currentGroup.length === 0 || slot.startMinutes < currentGroupEnd) {
      currentGroup.push(slot);
      currentGroupEnd = Math.max(currentGroupEnd, slot.endMinutes);
      continue;
    }

    laidOut.push(...layoutGroup(currentGroup));
    currentGroup = [slot];
    currentGroupEnd = slot.endMinutes;
  }

  if (currentGroup.length > 0) {
    laidOut.push(...layoutGroup(currentGroup));
  }

  return laidOut;
});

const formattedSelectedDate = computed(() => {
  const [year, month, day] = props.selectedDate.split('-').map(Number);
  const date = new Date(year, month - 1, day);

  return date.toLocaleDateString(currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric'
  });
});

function layoutGroup(group: TimelineLayout[]) {
  const columnsEnd: number[] = [];
  const laidOutGroup = group.map(slot => {
    let columnIndex = columnsEnd.findIndex(end => end <= slot.startMinutes);

    if (columnIndex === -1) {
      columnsEnd.push(slot.endMinutes);
      columnIndex = columnsEnd.length - 1;
    } else {
      columnsEnd[columnIndex] = slot.endMinutes;
    }

    return {
      ...slot,
      columnIndex
    };
  });

  const columnsCount = Math.max(1, columnsEnd.length);
  return laidOutGroup.map(slot => ({
    ...slot,
    columnsCount
  }));
}

function getCardClasses(layout: TimelineLayout) {
  const isDragging = draggingSlotId.value === layout.id;
  const isResizing = resizingSlotId.value === layout.id;
  const isSelected = props.selectedSlotId === layout.id;
  const isOverlapping = overlappingSlotIds.value.includes(layout.id);
  const isHovered = hoverSlotId.value === layout.id;
  const isApple = layout.source === 'apple';
  const showResizeCursor = isHovered && hoverIsResizeZone.value && !isDragging && !isResizing && !isApple;

  return [
    isApple
      ? isSelected
        ? 'border-purple-300 bg-purple-50 text-purple-900'
        : 'border-purple-200 bg-purple-100/80 text-purple-900 hover:bg-purple-100'
      : isSelected
      ? 'border-blue-300 bg-blue-50 text-blue-900'
      : 'border-blue-200 bg-blue-100/80 text-blue-900 hover:bg-blue-100',
    isDragging
      ? dragOutsideDay.value
        ? 'z-30 cursor-not-allowed shadow-lg opacity-95 border-red-300 bg-red-50 text-red-900'
        : 'z-30 cursor-grabbing shadow-lg opacity-95'
      : isResizing
      ? resizeOutsideDay.value
        ? 'z-30 cursor-ns-resize shadow-lg opacity-95 border-red-300 bg-red-50 text-red-900'
        : 'z-30 cursor-ns-resize shadow-lg opacity-95'
      : showResizeCursor
      ? 'cursor-ns-resize'
      : isApple
      ? 'cursor-pointer'
      : 'cursor-grab hover:shadow-md',
    !isDragging && !isResizing && isOverlapping ? 'border-amber-300 bg-amber-50 text-amber-900' : ''
  ].join(' ');
}

function getCardStyle(layout: TimelineLayout) {
  const widthPercent = 100 / layout.columnsCount;
  const leftPercent = layout.columnIndex * widthPercent;
  const isDragging = draggingSlotId.value === layout.id;
  const isResizing = resizingSlotId.value === layout.id;
  const currentTop = isDragging ? dragCurrentStartMinutes.value * PX_PER_MINUTE : layout.top;
  const currentHeight = isResizing
    ? Math.max((resizeCurrentEndMinutes.value - layout.startMinutes) * PX_PER_MINUTE, 48)
    : layout.height;

  return {
    top: `${currentTop}px`,
    height: `${currentHeight}px`,
    left: `calc(${leftPercent}% + 0.25rem)`,
    width: `calc(${widthPercent}% - 0.5rem)`
  };
}

function formatHourLabel(hour: number) {
  const date = new Date();
  date.setHours(hour, 0, 0, 0);

  return date.toLocaleTimeString(currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US', {
    hour: '2-digit',
    minute: '2-digit'
  });
}

function formatTimeRange(start: string, end: string) {
  const locale = currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US';
  const options: Intl.DateTimeFormatOptions = {
    hour: '2-digit',
    minute: '2-digit'
  };

  return `${new Date(start).toLocaleTimeString(locale, options)}–${new Date(end).toLocaleTimeString(locale, options)}`;
}

function durationLabel(durationMinutes: number) {
  if (durationMinutes % 60 === 0) {
    return `${durationMinutes / 60}h`;
  }

  return `${Math.floor(durationMinutes / 60)}h ${durationMinutes % 60}m`;
}

function handleDateInput(event: Event) {
  const target = event.target as HTMLInputElement;
  if (target.value) {
    emit('update:selectedDate', target.value);
  }
}

function shiftDate(days: number) {
  emit('update:selectedDate', addDays(props.selectedDate, days));
  actionError.value = null;
}

function goToToday() {
  emit('update:selectedDate', getTodayKey());
  actionError.value = null;
}

function handleCardMouseMove(event: MouseEvent, layout: TimelineLayout) {
  if (draggingSlotId.value || resizingSlotId.value) {
    return;
  }

  hoverSlotId.value = layout.id;
  hoverIsResizeZone.value = isResizeHandleZone(event, event.currentTarget as HTMLElement);
}

function handleCardMouseLeave(layout: TimelineLayout) {
  if (hoverSlotId.value === layout.id) {
    hoverSlotId.value = null;
    hoverIsResizeZone.value = false;
  }
}

function handleCardMouseDown(event: MouseEvent, layout: TimelineLayout) {
  if (event.button !== 0 || calendarStore.isDragUpdating) {
    return;
  }

  // Apple Calendar events are read-only, no drag/resize
  if (layout.source === 'apple' || layout.read_only) {
    emit('select', layout.id);
    return;
  }

  if (isResizeHandleZone(event, event.currentTarget as HTMLElement)) {
    handleResizeStart(event, layout);
    return;
  }

  handleDragStart(event, layout);
}

function handleDragStart(event: MouseEvent, layout: TimelineLayout) {
  draggingSlotId.value = layout.id;
  dragPointerStartY.value = event.clientY;
  dragOriginalStartMinutes.value = layout.startMinutes;
  dragCurrentStartMinutes.value = layout.startMinutes;
  dragDurationMinutes.value = layout.durationMinutes;
  dragMoved.value = false;
  dragOutsideDay.value = false;
  overlappingSlotIds.value = [];
  dragOverlapWarning.value = null;
  dragPreviewTop.value = layout.top;
  dragPreviewLabel.value = formatPreviewTime(layout.startMinutes);
  actionError.value = null;

  document.body.style.userSelect = 'none';
  document.body.style.cursor = 'grabbing';

  window.addEventListener('mousemove', handleDragMove);
  window.addEventListener('mouseup', handleDragEnd);
}

function handleDragMove(event: MouseEvent) {
  if (!draggingSlotId.value) {
    return;
  }

  const deltaY = event.clientY - dragPointerStartY.value;
  const rawMinutes = dragOriginalStartMinutes.value + deltaY / PX_PER_MINUTE;
  const target = getDragTarget({
    rawStartMinutes: rawMinutes,
    durationMinutes: dragDurationMinutes.value,
    snapMinutes: SNAP_MINUTES,
    dayMinutes: DAY_MINUTES
  });

  dragCurrentStartMinutes.value = target.displayStartMinutes;
  dragOutsideDay.value = target.isOutsideDay;
  dragPreviewTop.value = target.displayStartMinutes * PX_PER_MINUTE;
  dragPreviewLabel.value = formatPreviewTime(target.displayStartMinutes);

  if (target.isOutsideDay) {
    overlappingSlotIds.value = [];
    dragOverlapWarning.value = null;
  } else {
    overlappingSlotIds.value = findOverlappingRangeIds(
      timedLayouts.value,
      draggingSlotId.value,
      target.snappedStartMinutes,
      target.snappedStartMinutes + dragDurationMinutes.value
    );
    dragOverlapWarning.value = overlappingSlotIds.value.length > 0 ? t.value.calendar.overlapWarning : null;
  }

  if (Math.abs(deltaY) > 3) {
    dragMoved.value = true;
  }
}

async function handleDragEnd() {
  const slotId = draggingSlotId.value;
  const wasOutsideDay = dragOutsideDay.value;
  cleanupDragListeners();

  if (!slotId) {
    resetInteractionState();
    return;
  }

  if (!dragMoved.value) {
    emit('select', slotId);
    resetInteractionState();
    return;
  }

  if (wasOutsideDay) {
    actionError.value = t.value.calendar.cannotDragOutsideDay;
    emit('select', slotId);
    resetInteractionState();
    return;
  }

  const nextStartMinutes = snapMinutes(dragCurrentStartMinutes.value);
  const currentLayout = timedLayouts.value.find(slot => slot.id === slotId);

  if (!currentLayout || nextStartMinutes === currentLayout.startMinutes) {
    emit('select', slotId);
    resetInteractionState();
    return;
  }

  const nextStart = setTimeOnDate(props.selectedDate, nextStartMinutes);
  const nextEnd = setTimeOnDate(props.selectedDate, nextStartMinutes + dragDurationMinutes.value);

  const previousSlot = calendarStore.applyOptimisticSlotUpdate(slotId, {
    start_time: nextStart.toISOString(),
    end_time: nextEnd.toISOString()
  });

  emit('select', slotId);

  const updated = await calendarStore.updateSlot(
    slotId,
    {
      start_time: nextStart.toISOString(),
      end_time: nextEnd.toISOString()
    },
    'drag'
  );

  if (!updated && previousSlot) {
    calendarStore.restoreSlot(previousSlot);
    actionError.value = calendarStore.error?.message || t.value.calendar.rescheduleFailed;
  } else {
    actionError.value = null;
    dragOverlapWarning.value = overlappingSlotIds.value.length > 0 ? t.value.calendar.overlapWarning : null;
  }

  resetInteractionState();
}

function handleResizeStart(event: MouseEvent, layout: TimelineLayout) {
  event.preventDefault();
  event.stopPropagation();

  resizingSlotId.value = layout.id;
  resizePointerStartY.value = event.clientY;
  resizeOriginalEndMinutes.value = layout.endMinutes;
  resizeCurrentEndMinutes.value = layout.endMinutes;
  resizeMoved.value = false;
  resizeOutsideDay.value = false;
  overlappingSlotIds.value = [];
  dragOverlapWarning.value = null;
  dragPreviewTop.value = layout.endMinutes * PX_PER_MINUTE;
  dragPreviewLabel.value = formatPreviewTime(layout.endMinutes);
  actionError.value = null;

  document.body.style.userSelect = 'none';
  document.body.style.cursor = 'ns-resize';

  window.addEventListener('mousemove', handleResizeMove);
  window.addEventListener('mouseup', handleResizeEnd);
}

function handleResizeMove(event: MouseEvent) {
  const slotId = resizingSlotId.value;
  if (!slotId) {
    return;
  }

  const currentLayout = timedLayouts.value.find(slot => slot.id === slotId);
  if (!currentLayout) {
    return;
  }

  const deltaY = event.clientY - resizePointerStartY.value;
  const rawEndMinutes = resizeOriginalEndMinutes.value + deltaY / PX_PER_MINUTE;
  const target = getResizeTarget({
    rawEndMinutes,
    startMinutes: currentLayout.startMinutes,
    snapMinutes: SNAP_MINUTES,
    dayMinutes: DAY_MINUTES,
    minDurationMinutes: SNAP_MINUTES
  });

  resizeCurrentEndMinutes.value = target.displayEndMinutes;
  resizeOutsideDay.value = target.isOutsideDay;
  dragPreviewTop.value = target.displayEndMinutes * PX_PER_MINUTE;
  dragPreviewLabel.value = formatPreviewTime(target.displayEndMinutes);

  overlappingSlotIds.value = findOverlappingRangeIds(
    timedLayouts.value,
    slotId,
    currentLayout.startMinutes,
    target.displayEndMinutes
  );
  dragOverlapWarning.value = overlappingSlotIds.value.length > 0 ? t.value.calendar.overlapWarning : null;

  if (Math.abs(deltaY) > 3) {
    resizeMoved.value = true;
  }
}

async function handleResizeEnd() {
  const slotId = resizingSlotId.value;
  cleanupResizeListeners();

  if (!slotId) {
    resetInteractionState();
    return;
  }

  if (!resizeMoved.value) {
    emit('select', slotId);
    resetInteractionState();
    return;
  }

  const currentLayout = timedLayouts.value.find(slot => slot.id === slotId);
  const nextEndMinutes = snapMinutes(Math.max(resizeCurrentEndMinutes.value, (currentLayout?.startMinutes ?? 0) + SNAP_MINUTES));

  if (!currentLayout || nextEndMinutes === currentLayout.endMinutes) {
    emit('select', slotId);
    resetInteractionState();
    return;
  }

  const nextEnd = setTimeOnDate(props.selectedDate, nextEndMinutes);
  const previousSlot = calendarStore.applyOptimisticSlotUpdate(slotId, {
    end_time: nextEnd.toISOString()
  });

  emit('select', slotId);

  const updated = await calendarStore.updateSlot(
    slotId,
    {
      end_time: nextEnd.toISOString()
    },
    'drag'
  );

  if (!updated && previousSlot) {
    calendarStore.restoreSlot(previousSlot);
    actionError.value = calendarStore.error?.message || t.value.calendar.rescheduleFailed;
  } else {
    actionError.value = null;
    dragOverlapWarning.value = overlappingSlotIds.value.length > 0 ? t.value.calendar.overlapWarning : null;
  }

  resetInteractionState();
}

function resetInteractionState() {
  draggingSlotId.value = null;
  resizingSlotId.value = null;
  dragPreviewTop.value = null;
  dragPreviewLabel.value = '';
  dragMoved.value = false;
  dragCurrentStartMinutes.value = 0;
  dragOriginalStartMinutes.value = 0;
  dragDurationMinutes.value = 0;
  dragOutsideDay.value = false;
  resizeMoved.value = false;
  resizeCurrentEndMinutes.value = 0;
  resizeOriginalEndMinutes.value = 0;
  resizeOutsideDay.value = false;
  overlappingSlotIds.value = [];
  hoverSlotId.value = null;
  hoverIsResizeZone.value = false;
  document.body.style.userSelect = '';
  document.body.style.cursor = '';
}

function cleanupDragListeners() {
  window.removeEventListener('mousemove', handleDragMove);
  window.removeEventListener('mouseup', handleDragEnd);
}

function cleanupResizeListeners() {
  window.removeEventListener('mousemove', handleResizeMove);
  window.removeEventListener('mouseup', handleResizeEnd);
}

onBeforeUnmount(() => {
  cleanupDragListeners();
  cleanupResizeListeners();
  resetInteractionState();
});

function isSlotOverlappingDay(slot: CalendarSlot, dateKey: string) {
  // Parse the selected date range (entire day)
  const [year, month, day] = dateKey.split('-').map(Number);
  const selectedStart = new Date(year, month - 1, day, 0, 0, 0, 0);
  const selectedEnd = new Date(year, month - 1, day + 1, 0, 0, 0, 0);

  // Parse the slot's start and end times
  const slotStart = new Date(slot.start_time);
  const slotEnd = new Date(slot.end_time);

  // Check if there's an overlap between the slot and the selected day
  // Two intervals [a_start, a_end] and [b_start, b_end] overlap if:
  // a_start < b_end AND b_start < a_end
  return slotStart < selectedEnd && selectedStart < slotEnd;
}

function getDayBounds(dateKey: string) {
  const [year, month, day] = dateKey.split('-').map(Number);
  const start = new Date(year, month - 1, day, 0, 0, 0, 0);
  const end = new Date(year, month - 1, day + 1, 0, 0, 0, 0);
  return { start, end };
}

function getMinutesFromDayStart(timestamp: Date, dayStart: Date) {
  const diffMs = timestamp.getTime() - dayStart.getTime();
  return Math.floor(diffMs / 60000);
}

function clampMinutes(value: number, min = 0, max = DAY_MINUTES) {
  return Math.min(max, Math.max(min, value));
}

function isResizeHandleZone(event: MouseEvent, element: HTMLElement | null) {
  if (!element) {
    return false;
  }

  const rect = element.getBoundingClientRect();
  const handleHeight = Math.min(12, Math.max(8, rect.height * 0.2));
  return event.clientY >= rect.bottom - handleHeight;
}

function snapMinutes(value: number) {
  return clampMinutes(Math.round(value / SNAP_MINUTES) * SNAP_MINUTES);
}

function setTimeOnDate(dateKey: string, minutes: number) {
  const [year, month, day] = dateKey.split('-').map(Number);
  const safeMinutes = clampMinutes(minutes, 0, DAY_MINUTES);
  const hours = Math.floor(safeMinutes / 60);
  const mins = safeMinutes % 60;
  return new Date(year, month - 1, day, hours, mins, 0, 0);
}

function formatPreviewTime(minutes: number) {
  const date = setTimeOnDate(props.selectedDate, minutes);
  return date.toLocaleTimeString(currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US', {
    hour: '2-digit',
    minute: '2-digit'
  });
}

function addDays(dateKey: string, days: number) {
  const [year, month, day] = dateKey.split('-').map(Number);
  const date = new Date(year, month - 1, day);
  date.setDate(date.getDate() + days);

  const nextYear = date.getFullYear();
  const nextMonth = `${date.getMonth() + 1}`.padStart(2, '0');
  const nextDay = `${date.getDate()}`.padStart(2, '0');
  return `${nextYear}-${nextMonth}-${nextDay}`;
}

function getTodayKey() {
  const date = new Date();
  const year = date.getFullYear();
  const month = `${date.getMonth() + 1}`.padStart(2, '0');
  const day = `${date.getDate()}`.padStart(2, '0');
  return `${year}-${month}-${day}`;
}
</script>
