<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <!-- Header -->
    <div class="px-6 py-4 border-b">
      <div class="flex items-center justify-between">
        <div>
          <h2 class="text-lg font-medium text-gray-900">{{ t.inbox.title }}</h2>
          <p class="text-sm text-gray-500 mt-1">
            {{ itemCount }} {{ itemCount === 1 ? t.inbox.itemCount.singular : t.inbox.itemCount.plural }}
          </p>
        </div>
        <button
          @click="fetchInboxItems()"
          class="px-3 py-2 text-sm text-gray-600 hover:text-gray-900 transition-colors"
          :disabled="loading"
        >
          <svg class="w-4 h-4" :class="{ 'animate-spin': loading }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
        </button>
      </div>
    </div>

    <!-- Loading State -->
    <div v-if="loading && !hasItems" class="p-8 text-center">
      <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
      <p class="mt-2 text-sm text-gray-600">{{ t.inbox.loading }}</p>
    </div>

    <!-- Error State -->
    <div v-else-if="error" class="p-6 m-4 bg-red-50 border border-red-200 rounded-md">
      <div class="flex items-start">
        <div class="flex-shrink-0">
          <svg class="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
            <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.28 7.22a.75.75 0 00-1.06 1.06L8.94 10l-1.72 1.72a.75.75 0 101.06 1.06L10 11.06l1.72 1.72a.75.75 0 101.06-1.06L11.06 10l1.72-1.72a.75.75 0 00-1.06-1.06L10 8.94 8.28 7.22z" clip-rule="evenodd" />
          </svg>
        </div>
        <div class="ml-3 flex-1">
          <h3 class="text-sm font-medium text-red-800">
            {{ t.inbox.errorTitle }}
          </h3>
          <div class="mt-2 text-sm text-red-700">
            <p>{{ error }}</p>
          </div>
          <div class="mt-4">
            <button
              @click="clearError()"
              class="text-sm text-red-800 hover:text-red-900 font-medium"
            >
              {{ t.inbox.errorDismiss }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else-if="!hasItems" class="p-12 text-center">
      <div class="bg-gray-50 rounded-full p-4 w-16 h-16 mx-auto mb-4 flex items-center justify-center">
        <svg class="h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4" />
        </svg>
      </div>
      <h3 class="text-lg font-medium text-gray-900 mb-1">{{ t.inbox.emptyTitle }}</h3>
      <p class="text-sm text-gray-500 max-w-sm mx-auto">
        {{ t.inbox.emptyDescription }}
      </p>
    </div>

    <!-- Inbox Items List -->
    <div v-else class="divide-y divide-gray-200">
      <div
        v-for="item in visibleItems"
        :key="item.id"
        class="px-6 py-4 hover:bg-gray-50 transition-colors group relative"
        :class="{ 'ring-2 ring-blue-500': isSelected(item.id) }"
      >
        <div class="flex items-start gap-4">
          <!-- Checkbox -->
          <div class="flex-shrink-0 pt-1">
            <input
              type="checkbox"
              :checked="isSelected(item.id)"
              @change="toggleSelection(item.id)"
              class="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
            />
          </div>

          <!-- Status Indicator -->
          <div class="flex-shrink-0 pt-1">
            <div
              class="w-3 h-3 rounded-full"
              :class="getStatusColor(item.status)"
              :title="getStatusText(item.status) + (parsedDraft(item)?.confidence?.score ? ` (${Math.round(parsedDraft(item).confidence.score * 100)}%)` : '')"
            >
              <div
                v-if="item.status === 'enriching'"
                class="w-3 h-3 rounded-full bg-blue-500 animate-pulse"
              ></div>
            </div>
          </div>

          <!-- Content -->
          <div class="flex-1 min-w-0">
            <div class="flex items-start justify-between gap-4">
              <div class="flex-1">
                <div class="flex items-center gap-2 mb-1">
                  <span class="text-xs font-medium text-gray-500 uppercase tracking-wide">
                    {{ getStatusText(item.status) }}
                  </span>
                  <span class="text-xs text-gray-400">•</span>
                  <span class="text-xs text-gray-400">
                    {{ formatRelativeTime(item.created_at) }}
                  </span>
                  <!-- AI/Fallback badge -->
                  <span 
                    v-if="isAIEnriched(item)" 
                    class="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-full font-medium"
                    :class="getConfidenceClass(parsedDraft(item)?.confidence?.score)"
                  >
                    <svg v-if="isAISource(item)" class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                      <path fill-rule="evenodd" d="M12.316 3.051a1 1 0 01.633 1.265l-4 12a1 1 0 11-1.898-.632l4-12a1 1 0 011.265-.633zM5.707 6.293a1 1 0 010 1.414L3.414 10l2.293 2.293a1 1 0 11-1.414 1.414l-3-3a1 1 0 010-1.414l3-3a1 1 0 011.414 0zm8.586 0a1 1 0 011.414 0l3 3a1 1 0 010 1.414l-3 3a1 1 0 11-1.414-1.414L16.586 10l-2.293-2.293a1 1 0 010-1.414z" clip-rule="evenodd" />
                    </svg>
                    <svg v-else class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                      <path fill-rule="evenodd" d="M11.49 3.17c-.38-1.56-2.6-1.56-2.98 0a1.532 1.532 0 01-2.286.948c-1.372-.836-2.942.734-2.106 2.106.54.886.061 2.042-.947 2.287-1.561.379-1.561 2.6 0 2.978a1.532 1.532 0 01.947 2.287c-.836 1.372.734 2.942 2.106 2.106a1.532 1.532 0 012.287.947c.379 1.561 2.6 1.561 2.978 0a1.533 1.533 0 012.287-.947c1.372.836 2.942-.734 2.106-2.106a1.533 1.533 0 01.947-2.287c1.561-.379 1.561-2.6 0-2.978a1.532 1.532 0 01-.947-2.287c.836-1.372-.734-2.942-2.106-2.106a1.532 1.532 0 01-2.287-.947zM10 13a3 3 0 100-6 3 3 0 000 6z" clip-rule="evenodd" />
                    </svg>
                    {{ isAISource(item) ? t.inbox.badges.ai : t.inbox.badges.fallback }}
                  </span>
                </div>
                
                <p class="text-sm text-gray-500 line-clamp-2 mb-1 italic">
                  "{{ item.text }}"
                </p>

                <!-- Key AI fields inline -->
                <div v-if="parsedDraft(item)?.task" class="flex flex-wrap items-center gap-x-4 gap-y-2 mt-2 text-sm">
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
                <div class="flex items-center gap-2 mt-4">
                  <!-- Re-enrich button -->
                  <button
                    v-if="item.status === 'captured' || item.status === 'failed' || item.status === 'enriched' || item.status === 'enriching'"
                    @click.stop="reEnrichItem(item.id)"
                    class="px-2.5 py-1.5 text-xs font-medium bg-purple-100 text-purple-700 rounded hover:bg-purple-200 transition-colors flex items-center gap-1"
                    :disabled="inboxStore.activeOperations.has(item.id)"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                    </svg>
                    {{ t.inbox.bulkActions.reEnrich }}
                    <span v-if="inboxStore.activeOperations.has(item.id)" class="ml-1">...</span>
                  </button>

                  <!-- Primary One-Click Action -->
                  <button
                    v-if="item.status === 'enriched'"
                    @click.stop="quickCreateTask(item)"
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
                    @click.stop="openMaterializeModal(item)"
                    class="px-3 py-1.5 text-xs font-medium bg-white text-gray-700 border border-gray-300 rounded hover:bg-gray-50 transition-colors"
                  >
                    {{ t.common.next }}
                  </button>

                  <!-- Process Actions -->
                  <button
                    v-if="item.status === 'captured'"
                    @click.stop="enrichItem(item.id)"
                    class="px-3 py-1.5 text-xs font-medium bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors"
                  >
                    {{ t.common.processing }}
                  </button>

                  <button
                    v-if="item.status === 'failed'"
                    @click.stop="enrichItem(item.id)"
                    class="px-3 py-1.5 text-xs font-medium bg-orange-600 text-white rounded hover:bg-orange-700 transition-colors"
                  >
                    {{ t.common.tryAgain }}
                  </button>

                  <div class="flex-1"></div>

                  <!-- Discard Action -->
                  <button
                    v-if="item.status !== 'materialized' && item.status !== 'auto_materialized'"
                    @click.stop="discardItem(item.id)"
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
        </div>
      </div>
    </div>

    <!-- Bulk Action Bar -->
    <div 
      v-if="selectedCount > 0" 
      class="px-6 py-3 bg-blue-50 border-t border-blue-100 flex items-center justify-between"
    >
      <div class="flex items-center gap-2">
        <span class="text-sm font-medium text-blue-800">
          {{ selectedCount }} {{ t.inbox.itemCount[selectedCount === 1 ? 'singular' : 'plural'] }} {{ t.common.selected }}
        </span>
        <button
          @click="clearSelection"
          class="text-xs text-blue-600 hover:text-blue-800 font-medium"
        >
          {{ t.common.deselect }}
        </button>
      </div>
      <div class="flex items-center gap-2">
        <button
          @click="confirmAndBulkReEnrich"
          class="px-3 py-1.5 text-xs font-medium bg-purple-100 text-purple-700 rounded hover:bg-purple-200 transition-colors"
        >
          {{ t.inbox.bulkActions.reEnrichSelected }}
        </button>
        <button
          @click="confirmAndBulkMaterialize"
          class="px-3 py-1.5 text-xs font-medium bg-blue-100 text-blue-700 rounded hover:bg-blue-200 transition-colors"
        >
          {{ t.inbox.bulkActions.materializeSelected }}
        </button>
        <button
          @click="confirmAndBulkDelete"
          class="px-3 py-1.5 text-xs font-medium bg-red-100 text-red-700 rounded hover:bg-red-200 transition-colors"
        >
          {{ t.inbox.bulkActions.deleteSelected }}
        </button>
      </div>
    </div>

    <!-- Materialize Modal -->
    <MaterializeModal
      :visible="showMaterializeModal"
      :item="selectedItem"
      @close="closeMaterializeModal"
      @created="handleTaskCreated"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { storeToRefs } from 'pinia';
import { useInboxStore } from '@/stores/inbox';
import { useLanguage } from '@/composables/useLanguage';
import MaterializeModal from './MaterializeModal.vue';
import type { InboxItem } from '@/types/inbox';

const emit = defineEmits<{
  created: []
}>();

const inboxStore = useInboxStore();
const { t } = useLanguage();

// Store state
const { loading, error, items, selectedCount } = storeToRefs(inboxStore);

// Local state
const showMaterializeModal = ref(false);
const selectedItem = ref<InboxItem | null>(null);

// Computed
const visibleItems = computed(() => {
  const seen = new Set<string>();

  return items.value.filter(item => {
    if (
      item.status === 'materialized' ||
      item.status === 'auto_materialized' ||
      item.status === 'discarded'
    ) {
      return false;
    }

    if (seen.has(item.id)) {
      return false;
    }

    seen.add(item.id);
    return true;
  });
});

const hasItems = computed(() => visibleItems.value.length > 0);
const itemCount = computed(() => visibleItems.value.length);

// Polling interval
let pollInterval: number | null = null;

// Actions
const fetchInboxItems = () => {
  inboxStore.fetchInboxItems();
};

const clearError = () => {
  inboxStore.clearError();
};

const enrichItem = async (id: string) => {
  try {
    await inboxStore.enrichItem(id);
  } catch (error) {
    console.error('Failed to enrich item:', error);
  }
};

const reEnrichItem = async (id: string) => {
  try {
    await inboxStore.reEnrichItem(id);
  } catch (error) {
    console.error('Failed to re-enrich item:', error);
  }
};

const quickCreateTask = async (item: InboxItem) => {
  try {
    await inboxStore.materializeItem(item.id, {});
    emit('created');
    fetchInboxItems();
  } catch (error) {
    console.error('Failed to quick-create task:', error);
  }
};

const discardItem = async (id: string) => {
  if (confirm('Discard this item? It will not reappear.')) {
    try {
      await inboxStore.discardItem(id);
    } catch (error) {
      console.error('Failed to discard item:', error);
    }
  }
};

const openMaterializeModal = (item: InboxItem) => {
  selectedItem.value = item;
  showMaterializeModal.value = true;
};

const closeMaterializeModal = () => {
  showMaterializeModal.value = false;
  selectedItem.value = null;
};

const handleTaskCreated = () => {
  fetchInboxItems();
  emit('created');
};

// Selection actions
const isSelected = (id: string) => inboxStore.isSelected(id);
const toggleSelection = (id: string) => inboxStore.toggleSelection(id);
const clearSelection = () => inboxStore.clearSelection();

// Bulk actions
const confirmAndBulkDelete = async () => {
  const ids = Array.from(inboxStore.selectedIds);
  const count = ids.length;
  const message = t.value.inbox.bulkActions.confirmDelete.replace('{count}', count.toString());
  
  if (confirm(message)) {
    try {
      await inboxStore.bulkDelete(ids);
      fetchInboxItems();
    } catch (error) {
      console.error('Failed to bulk delete:', error);
    }
  }
};

const confirmAndBulkMaterialize = async () => {
  const ids = Array.from(inboxStore.selectedIds);
  const count = ids.length;
  const message = t.value.inbox.bulkActions.confirmMaterialize.replace('{count}', count.toString());
  
  if (confirm(message)) {
    try {
      await inboxStore.bulkMaterialize(ids);
      emit('created');
      fetchInboxItems();
    } catch (error) {
      console.error('Failed to bulk materialize:', error);
    }
  }
};

const confirmAndBulkReEnrich = async () => {
  const ids = Array.from(inboxStore.selectedIds);
  const count = ids.length;
  const message = t.value.inbox.bulkActions.confirmReEnrich.replace('{count}', count.toString());
  
  if (confirm(message)) {
    try {
      await inboxStore.bulkEnrich(ids);
      setTimeout(() => {
        fetchInboxItems();
      }, 2000);
    } catch (error) {
      console.error('Failed to bulk re-enrich:', error);
    }
  }
};

// Helper functions
const getStatusColor = (status: string): string => {
  const colors: Record<string, string> = {
    captured: 'bg-gray-400',
    enriching: 'bg-blue-500',
    enriched: 'bg-green-500',
    materialized: 'bg-indigo-500',
    auto_materialized: 'bg-purple-500',
    discarded: 'bg-gray-200',
    failed: 'bg-red-500'
  };
  return colors[status] || 'bg-gray-400';
};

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
  return !!(draft?.confidence?.score || draft?.metadata?.model);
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

// Lifecycle
onMounted(() => {
  fetchInboxItems();
  
  pollInterval = window.setInterval(() => {
    if (!loading.value) {
      fetchInboxItems();
    }
  }, 15000);
});

onUnmounted(() => {
  if (pollInterval) {
    clearInterval(pollInterval);
  }
});
</script>
