<template>
  <div 
    class="border rounded-lg p-4 hover:shadow-sm transition-shadow bg-white"
    :class="{
      'ring-2 ring-blue-500': isSelected,
      'border-gray-200': !isSelected,
      'border-blue-300': isSelected
    }"
  >
    <div class="flex items-start gap-3">
      <!-- Selection checkbox -->
      <div class="flex-shrink-0 pt-1">
        <input
          type="checkbox"
          :checked="isSelected"
          @change="$emit('toggle-select')"
          class="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
        />
      </div>

      <!-- Main content -->
      <div class="flex-1 min-w-0">
        <div class="flex items-center justify-between gap-4 mb-2">
          <div class="flex items-center gap-2">
            <span class="text-xs font-medium text-gray-500 uppercase tracking-wide">
              {{ getStatusText(item.status) }}
            </span>
            <span class="text-xs text-gray-400">•</span>
            <span class="text-xs text-gray-400">
              {{ formatRelativeTime(item.created_at) }}
            </span>
            
            <!-- AI/Fallback badge -->
            <span 
              v-if="parsedDraft(item)?.confidence?.score || parsedDraft(item)?.metadata?.model" 
              class="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-full font-medium"
              :class="getConfidenceClass(parsedDraft(item)?.confidence?.score)"
            >
              <svg v-if="isAIEnriched(item)" class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M12.316 3.051a1 1 0 01.633 1.265l-4 12a1 1 0 11-1.898-.632l4-12a1 1 0 011.265-.633zM5.707 6.293a1 1 0 010 1.414L3.414 10l2.293 2.293a1 1 0 11-1.414 1.414l-3-3a1 1 0 010-1.414l3-3a1 1 0 011.414 0zm8.586 0a1 1 0 011.414 0l3 3a1 1 0 010 1.414l-3 3a1 1 0 11-1.414-1.414L16.586 10l-2.293-2.293a1 1 0 010-1.414z" clip-rule="evenodd" />
              </svg>
              <svg v-else class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M11.49 3.17c-.38-1.56-2.6-1.56-2.98 0a1.532 1.532 0 01-2.286.948c-1.372-.836-2.942.734-2.106 2.106.54.886.061 2.042-.947 2.287-1.561.379-1.561 2.6 0 2.978a1.532 1.532 0 01.947 2.287c-.836 1.372.734 2.942 2.106 2.106a1.532 1.532 0 012.287.947c.379 1.561 2.6 1.561 2.978 0a1.533 1.533 0 012.287-.947c1.372.836 2.942-.734 2.106-2.106a1.533 1.533 0 01.947-2.287c1.561-.379 1.561-2.6 0-2.978a1.532 1.532 0 01-.947-2.287c.836-1.372-.734-2.942-2.106-2.106a1.532 1.532 0 01-2.287-.947zM10 13a3 3 0 100-6 3 3 0 000 6z" clip-rule="evenodd" />
              </svg>
              {{ isAISource(item) ? t.inbox.badges.ai : t.inbox.badges.fallback }}
            </span>
          </div>
        </div>

        <p class="text-sm text-gray-500 line-clamp-2 mb-3 italic">
          "{{ item.text }}"
        </p>

        <!-- Key AI fields inline -->
        <div v-if="parsedDraft(item)?.task" class="flex flex-wrap items-center gap-x-4 gap-y-2 mb-4 text-sm">
          <div class="flex items-center gap-2">
            <span class="font-semibold text-gray-900">{{ parsedDraft(item).task.title }}</span>
            <span 
              v-if="parsedDraft(item).task.estimated_duration_minutes" 
              class="flex items-center gap-1 text-xs bg-blue-50 text-blue-700 px-2 py-1 rounded-full border border-blue-200"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              {{ parsedDraft(item).task.estimated_duration_minutes }}m
            </span>
          </div>
          <div class="flex items-center gap-1.5 text-gray-600">
            <span 
              class="text-[10px] font-bold uppercase px-1 rounded"
              :class="getPriorityClass(parsedDraft(item).task.priority)"
            >
              {{ getPriorityLabel(parsedDraft(item).task.priority) }}
            </span>
            <span v-if="parsedDraft(item).task.deadline_hint || parsedDraft(item).task.due_date" class="flex items-center gap-1 text-xs">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
              {{ parsedDraft(item).task.deadline_hint || formatDate(parsedDraft(item).task.due_date) }}
            </span>
          </div>
        </div>

        <!-- Action Buttons -->
        <div class="flex items-center gap-2">
          <!-- Re-enrich button -->
          <button
            v-if="item.status === 'captured' || item.status === 'failed' || item.status === 'enriched' || item.status === 'enriching'"
            @click="$emit('re-enrich')"
            class="px-2.5 py-1.5 text-xs font-medium bg-purple-100 text-purple-700 rounded hover:bg-purple-200 transition-colors flex items-center gap-1"
            :disabled="item.status === 'enriching'"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            Re-enrich
            <span v-if="item.status === 'enriching'" class="ml-1">...</span>
          </button>

          <!-- Primary One-Click Action -->
          <button
            v-if="item.status === 'enriched'"
            @click="$emit('quick-create')"
            class="px-4 py-1.5 text-xs font-semibold bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors shadow-sm flex items-center gap-2"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
            </svg>
            {{ t.materialize.createButton }}
          </button>

          <!-- Secondary Inspect/Edit Action -->
          <button
            v-if="item.status === 'enriched'"
            @click="$emit('inspect')"
            class="px-3 py-1.5 text-xs font-medium bg-white text-gray-700 border border-gray-300 rounded hover:bg-gray-50 transition-colors"
          >
            {{ t.common.next }}
          </button>

          <!-- Process Actions -->
          <button
            v-if="item.status === 'captured'"
            @click="$emit('enrich')"
            class="px-3 py-1.5 text-xs font-medium bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors"
          >
            {{ t.common.processing }}
          </button>

          <button
            v-if="item.status === 'failed'"
            @click="$emit('enrich')"
            class="px-3 py-1.5 text-xs font-medium bg-orange-600 text-white rounded hover:bg-orange-700 transition-colors"
          >
            {{ t.common.tryAgain }}
          </button>

          <div class="flex-1"></div>

          <!-- Discard Action -->
          <button
            v-if="item.status !== 'materialized' && item.status !== 'auto_materialized'"
            @click="$emit('discard')"
            class="px-2.5 py-1.5 text-xs font-medium text-gray-400 hover:text-red-600 transition-colors rounded hover:bg-red-50"
            title="Discard"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { InboxItem } from '@/types/inbox';
import { useLanguage } from '@/composables/useLanguage';

const { t } = useLanguage();

defineProps<{
  item: InboxItem;
  isSelected: boolean;
}>();

defineEmits<{
  'toggle-select': [];
  're-enrich': [];
  'quick-create': [];
  'inspect': [];
  'enrich': [];
  'discard': [];
}>();

// Helper functions
const getStatusText = (status: string): string => {
  const statusMap: Record<string, string> = {
    captured: 'Captured',
    enriching: 'Enriching',
    enriched: 'Ready',
    materialized: 'Materialized',
    auto_materialized: 'Auto-Materialized',
    discarded: 'Discarded',
    failed: 'Failed'
  };
  return statusMap[status] || status;
};

const parsedDraft = (item: InboxItem) => {
  if (!item.task_draft_json) return null;
  try {
    return JSON.parse(item.task_draft_json);
  } catch {
    return null;
  }
};

const isAIEnriched = (item: InboxItem): boolean => {
  const draft = parsedDraft(item);
  if (!draft) return false;
  return !!(draft.confidence?.score || draft.metadata?.model);
};

const isAISource = (item: InboxItem): boolean => {
  const draft = parsedDraft(item);
  if (!draft?.metadata?.model) return false;
  return draft.metadata.model !== 'deterministic-fallback';
};

const getConfidenceClass = (score: number | undefined) => {
  if (!score) return 'bg-gray-100 text-gray-600';
  if (score >= 0.89) return 'bg-green-100 text-green-700';
  if (score >= 0.6) return 'bg-blue-100 text-blue-700';
  return 'bg-gray-100 text-gray-600';
};

const getPriorityClass = (priority: string) => {
  const classes: Record<string, string> = {
    low: 'bg-gray-100 text-gray-600',
    medium: 'bg-blue-100 text-blue-700',
    high: 'bg-orange-100 text-orange-700',
    urgent: 'bg-red-100 text-red-700'
  };
  return classes[priority] || classes.medium;
};

const getPriorityLabel = (priority: string | undefined): string => {
  const priorityMap: Record<string, string> = {
    low: t.value.priority.low,
    medium: t.value.priority.medium,
    high: t.value.priority.high,
    urgent: t.value.priority.urgent
  };
  return priorityMap[priority || ''] || priority || '';
};

const formatDate = (dateString: string | undefined): string => {
  if (!dateString) return '';
  return new Date(dateString).toLocaleDateString();
};

const formatRelativeTime = (dateString: string): string => {
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return t.value.time.justNow;
  if (diffMins < 60) return t.value.time.minutesAgo.replace('{n}', diffMins.toString());
  if (diffHours < 24) return t.value.time.hoursAgo.replace('{n}', diffHours.toString());
  if (diffDays < 7) return t.value.time.daysAgo.replace('{n}', diffDays.toString());
  return date.toLocaleDateString();
};
</script>