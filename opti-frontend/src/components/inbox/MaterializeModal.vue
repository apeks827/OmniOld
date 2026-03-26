<template>
  <div v-if="visible" class="fixed inset-0 z-50 overflow-y-auto">
    <!-- Backdrop -->
    <div class="fixed inset-0 bg-black bg-opacity-50 transition-opacity" @click="closeModal"></div>
    
    <!-- Modal -->
    <div class="flex min-h-full items-center justify-center p-4">
      <div class="relative bg-white rounded-lg shadow-xl w-full max-w-2xl">
        <!-- Header -->
        <div class="flex items-center justify-between p-6 border-b">
          <h3 class="text-lg font-medium text-gray-900">{{ t.materialize.title }}</h3>
          <button
            @click="closeModal"
            class="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <!-- Content -->
        <div class="p-6 space-y-6">
          <!-- Original Text -->
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              {{ t.materialize.originalText }}
            </label>
            <div class="p-3 bg-gray-50 rounded border text-sm text-gray-600">
              {{ item?.text || t.materialize.noTextAvailable }}
            </div>
          </div>

          <!-- Parsed Draft Data -->
          <div v-if="parsedDraft" class="border-l-4 border-blue-500 pl-4">
            <h4 class="text-sm font-medium text-gray-900 mb-3">{{ t.materialize.aiDraftTitle }}</h4>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <div>
                <label class="block text-xs font-medium text-gray-500 mb-1">{{ t.materialize.taskTitleLabel }}</label>
                <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded">{{ parsedDraft.title }}</p>
              </div>
              <div>
                <label class="block text-xs font-medium text-gray-500 mb-1">{{ t.materialize.priorityLabel }}</label>
                <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded capitalize">{{ getPriorityLabel(parsedDraft.priority) }}</p>
              </div>
              <div v-if="parsedDraft.due_date">
                <label class="block text-xs font-medium text-gray-500 mb-1">{{ t.materialize.dueDateLabel }}</label>
                <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded">{{ formatDate(parsedDraft.due_date) }}</p>
              </div>
              <div>
                <label class="block text-xs font-medium text-gray-500 mb-1">Status</label>
                <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded">{{ t.tasks.status.pending }}</p>
              </div>
            </div>
            <div v-if="parsedDraft.description">
              <label class="block text-xs font-medium text-gray-500 mb-1">{{ t.materialize.descriptionLabel }}</label>
              <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded">{{ parsedDraft.description }}</p>
            </div>
          </div>

          <!-- Editable Form Fields -->
          <div class="pt-4 border-t">
            <h4 class="text-sm font-medium text-gray-900 mb-3">{{ t.materialize.editDetailsTitle }}</h4>
            
            <!-- Title Input -->
            <div class="mb-4">
              <label for="title" class="block text-sm font-medium text-gray-700 mb-2">
                {{ t.materialize.taskTitleLabel }} <span class="text-red-500">{{ t.materialize.taskTitleRequired }}</span>
              </label>
              <input
                id="title"
                v-model="form.title"
                type="text"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500 bg-white text-gray-900"
                :placeholder="t.materialize.taskTitlePlaceholder"
                required
              />
              <p v-if="errors.title" class="mt-1 text-sm text-red-600">{{ errors.title }}</p>
            </div>

            <!-- Description Input -->
            <div class="mb-4">
              <label for="description" class="block text-sm font-medium text-gray-700 mb-2">
                {{ t.materialize.descriptionLabel }}
              </label>
              <textarea
                id="description"
                v-model="form.description"
                rows="3"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500 bg-white text-gray-900"
                :placeholder="t.materialize.descriptionPlaceholder"
              ></textarea>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <!-- Priority Select -->
              <div>
                <label for="priority" class="block text-sm font-medium text-gray-700 mb-2">
                  {{ t.materialize.priorityLabel }}
                </label>
                <select
                  id="priority"
                  v-model="form.priority"
                  class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500 bg-white text-gray-900"
                >
                  <option value="low">{{ t.priority.low }}</option>
                  <option value="medium">{{ t.priority.medium }}</option>
                  <option value="high">{{ t.priority.high }}</option>
                  <option value="urgent">{{ t.priority.urgent }}</option>
                </select>
              </div>

              <!-- Due Date Input -->
              <div>
                <label for="due_date" class="block text-sm font-medium text-gray-700 mb-2">
                  {{ t.materialize.dueDateLabel }}
                </label>
                <input
                  id="due_date"
                  v-model="form.due_date"
                  type="date"
                  class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500 bg-white text-gray-900"
                />
              </div>
            </div>

            <!-- Duration Input -->
            <div class="mt-4">
              <label for="estimated_duration" class="block text-sm font-medium text-gray-700 mb-2">
                {{ t.materialize.durationLabel }}
              </label>
              <input
                id="estimated_duration"
                v-model.number="form.estimated_duration_minutes"
                type="number"
                min="5"
                max="1440"
                step="5"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500 bg-white text-gray-900"
                :placeholder="t.materialize.durationPlaceholder"
              />
            </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="flex items-center justify-end gap-3 p-6 border-t">
          <button
            @click="closeModal"
            class="px-4 py-2 text-sm text-gray-700 hover:text-gray-900 transition-colors"
          >
            {{ t.materialize.cancelButton }}
          </button>
          <button
            @click="createTask"
            :disabled="loading"
            class="px-6 py-2 text-sm bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
          >
            <span v-if="loading">
              <svg class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
            </span>
            <span v-else>
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
              </svg>
            </span>
            <span>{{ loading ? t.materialize.creatingButton : t.materialize.createButton }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, watch, computed } from 'vue';
import { useInboxStore } from '@/stores/inbox';
import { useLanguage } from '@/composables/useLanguage';
import type { InboxItem } from '@/types/inbox';
import type { TaskPriority } from '@/types/task';

const props = defineProps<{
  visible: boolean;
  item: InboxItem | null;
}>();

const emit = defineEmits(['close', 'created']);

const inboxStore = useInboxStore();
const { t } = useLanguage();

const loading = ref(false);
const form = reactive<{
  title: string;
  description: string;
  priority: TaskPriority;
  due_date: string;
  estimated_duration_minutes: number | null;
}>({
  title: '',
  description: '',
  priority: 'medium',
  due_date: '',
  estimated_duration_minutes: null
});

const errors = reactive({
  title: ''
});

// Computed property for parsed draft data
const parsedDraft = computed(() => {
  if (!props.item?.task_draft_json) return null;
  try {
    const parsed = JSON.parse(props.item.task_draft_json);
    // Check if it's an EnrichedTaskDraft with nested task structure
    if (parsed.task) {
      return parsed.task; // Return the nested task object
    }
    return parsed; // Return as-is for legacy format
  } catch {
    return null;
  }
});

const getPriorityLabel = (priority: string | undefined): string => {
  const priorityMap: Record<string, string> = {
    low: t.value.priority.low,
    medium: t.value.priority.medium,
    high: t.value.priority.high,
    urgent: t.value.priority.urgent
  };
  return priorityMap[priority || ''] || priority || '';
};

// Watch for item changes to pre-fill form
watch(() => props.item, (newItem) => {
  if (newItem) {
    // Pre-fill title from item text as fallback
    form.title = newItem.text;
    
    // If there's enriched data, use it to pre-fill form
    if (parsedDraft.value) {
      form.title = parsedDraft.value.title || newItem.text;
      form.description = parsedDraft.value.description || '';
      form.priority = parsedDraft.value.priority || 'medium';
      form.estimated_duration_minutes = parsedDraft.value.estimated_duration_minutes || null;
      if (parsedDraft.value.due_date) {
        form.due_date = new Date(parsedDraft.value.due_date).toISOString().split('T')[0];
      }
    }
  }
}, { immediate: true });

// Validation
const validateForm = (): boolean => {
  errors.title = '';
  
  if (!form.title.trim()) {
    errors.title = t.value.materialize.taskTitleError;
    return false;
  }
  
  return true;
};

// Actions
const closeModal = () => {
  emit('close');
};

const createTask = async () => {
  if (!validateForm()) return;
  if (!props.item) return;
  
  loading.value = true;
  
  try {
    // Materialize the inbox item with user's final edits
    // The backend will create the task and mark the inbox item as materialized
    await inboxStore.materializeItem(props.item.id, {
      title: form.title.trim(),
      description: form.description.trim() || null,
      priority: form.priority,
      due_date: form.due_date ? new Date(form.due_date).toISOString() : null,
      estimated_duration_minutes: form.estimated_duration_minutes
    });

    // Reset form and close modal
    resetForm();
    closeModal();
    
    // Emit created event after everything succeeds
    emit('created');
  } catch (error) {
    console.error('Failed to materialize task:', error);
    // Show error to user
    alert(t.value.common.errorOccurred + '. ' + t.value.common.tryAgain);
  } finally {
    loading.value = false;
  }
};

const resetForm = () => {
  form.title = '';
  form.description = '';
  form.priority = 'medium';
  form.due_date = '';
  form.estimated_duration_minutes = null;
  errors.title = '';
};

// Reset form when modal closes
watch(() => props.visible, (visible) => {
  if (!visible) {
    resetForm();
  }
});

// Helper function for date formatting
const formatDate = (dateString: string) => {
  return new Date(dateString).toLocaleDateString();
};
</script>