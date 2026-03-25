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
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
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
        class="px-6 py-4 hover:bg-gray-50 transition-colors cursor-pointer"
        @click="handleItemClick(item)"
      >
        <div class="flex items-start gap-4">
          <!-- Status Indicator -->
          <div class="flex-shrink-0 pt-1">
            <div
              class="w-3 h-3 rounded-full"
              :class="getStatusColor(item.status)"
              :title="getStatusText(item.status)"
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
                </div>
                <p class="text-sm font-medium text-gray-900 mb-2">
                  {{ item.text }}
                </p>

                <!-- Enriched Preview (if available and expanded) -->
                <div
                  v-if="expandedItems[item.id] && item.task_draft_json"
                  class="mt-3 p-3 bg-blue-50 rounded-lg border border-blue-100"
                >
                  <div class="text-xs font-medium text-blue-900 mb-2">{{ t.materialize.aiDraftTitle }}:</div>
                  <div class="space-y-1 text-sm text-blue-800">
                    <div v-if="parsedDraft(item)?.title">
                      <span class="font-medium">{{ t.materialize.taskTitleLabel }}:</span> {{ parsedDraft(item)?.title }}
                    </div>
                    <div v-if="parsedDraft(item)?.description">
                      <span class="font-medium">{{ t.materialize.descriptionLabel }}:</span> {{ parsedDraft(item)?.description }}
                    </div>
                    <div class="flex gap-4">
                      <div v-if="parsedDraft(item)?.priority">
                        <span class="font-medium">{{ t.materialize.priorityLabel }}:</span> {{ getPriorityLabel(parsedDraft(item)?.priority) }}
                      </div>
                      <div v-if="parsedDraft(item)?.due_date">
                        <span class="font-medium">{{ t.materialize.dueDateLabel }}:</span> {{ formatDate(parsedDraft(item)?.due_date) }}
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Action Buttons -->
                <div class="flex items-center gap-2 mt-3">
                  <button
                    v-if="item.status === 'enriched'"
                    @click.stop="openMaterializeModal(item)"
                    class="px-3 py-1.5 text-xs font-medium bg-green-600 text-white rounded-md hover:bg-green-700 transition-colors"
                  >
                    {{ t.materialize.createButton }}
                  </button>

                  <button
                    v-if="item.status === 'captured'"
                    @click.stop="enrichItem(item.id)"
                    class="px-3 py-1.5 text-xs font-medium bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
                  >
                    {{ t.common.processing }}
                  </button>

                  <button
                    v-if="item.status === 'failed'"
                    @click.stop="enrichItem(item.id)"
                    class="px-3 py-1.5 text-xs font-medium bg-orange-600 text-white rounded-md hover:bg-orange-700 transition-colors"
                  >
                    {{ t.common.tryAgain }}
                  </button>

                  <button
                    v-if="item.task_draft_json && !expandedItems[item.id]"
                    @click.stop="toggleExpand(item.id)"
                    class="px-3 py-1.5 text-xs font-medium text-gray-600 hover:text-gray-900 transition-colors"
                  >
                    {{ t.common.next }} ▼
                  </button>

                  <button
                    v-if="expandedItems[item.id]"
                    @click.stop="toggleExpand(item.id)"
                    class="px-3 py-1.5 text-xs font-medium text-gray-600 hover:text-gray-900 transition-colors"
                  >
                    {{ t.common.back }} ▲
                  </button>

                  <button
                    v-if="item.status !== 'materialized' && item.status !== 'auto_materialized'"
                    @click.stop="discardItem(item.id)"
                    class="px-3 py-1.5 text-xs font-medium text-gray-600 hover:text-red-600 transition-colors"
                  >
                    {{ t.common.delete }}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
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
const { loading, error, items } = storeToRefs(inboxStore);

// Local state
const expandedItems = ref<Record<string, boolean>>({});
const showMaterializeModal = ref(false);
const selectedItem = ref<InboxItem | null>(null);

// Computed
const visibleItems = computed(() => {
  // Filter out materialized items by default
  return items.value.filter(item => item.status !== 'materialized' && item.status !== 'auto_materialized');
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
    // Refresh the item to get updated data
    setTimeout(() => {
      inboxStore.refreshItem(id);
    }, 1000);
  } catch (error) {
    console.error('Failed to enrich item:', error);
  }
};

const discardItem = async (id: string) => {
  if (confirm('Are you sure you want to discard this inbox item?')) {
    const index = items.value.findIndex(item => item.id === id);
    if (index !== -1) {
      items.value.splice(index, 1);
      delete expandedItems.value[id];
    }
  }
};

const toggleExpand = (id: string) => {
  expandedItems.value[id] = !expandedItems.value[id];
};

const handleItemClick = (item: InboxItem) => {
  if (item.status === 'enriched') {
    openMaterializeModal(item);
  } else {
    toggleExpand(item.id);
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
  // Refresh inbox to update status
  fetchInboxItems();
  emit('created');
};

// Helper functions
const getStatusColor = (status: string): string => {
  const colors: Record<string, string> = {
    captured: 'bg-gray-400',
    enriching: 'bg-blue-500',
    enriched: 'bg-green-500',
    materialized: 'bg-indigo-500',
    auto_materialized: 'bg-purple-500',
    failed: 'bg-red-500'
  };
  return colors[status] || 'bg-gray-400';
};

const getStatusText = (status: string): string => {
  const statusMap: Record<string, string> = {
    captured: 'Captured',
    enriching: 'Enriching',
    enriched: t.value.inbox.quickCapture.statusEnriching, // Using a similar key as "Ready to Review" is semantic
    materialized: 'Materialized',
    auto_materialized: 'Auto-Materialized',
    failed: 'Failed'
  };
  // Special case for "Ready to Review" to be more semantic
  if (status === 'enriched') return t.value.inbox.quickCapture.successSavedForReview;
  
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
  
  // Poll for updates every 10 seconds
  pollInterval = window.setInterval(() => {
    if (!loading.value) {
      fetchInboxItems();
    }
  }, 10000);
});

onUnmounted(() => {
  if (pollInterval) {
    clearInterval(pollInterval);
  }
});
</script>
