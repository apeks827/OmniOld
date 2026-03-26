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
            <label class="block text-sm font-medium text-gray-700 mb-2">
              {{ t.materialize.originalText }}
            </label>
            <div class="p-3 bg-gray-50 rounded border text-sm text-gray-600">
              {{ item?.text || t.materialize.noTextAvailable }}
            </div>
          </div>

          <!-- Editable Form Fields -->
          <div class="pt-4 border-t">
            <h4 class="text-sm font-medium text-gray-900 mb-3">{{ t.materialize.editDetailsTitle }}</h4>
            
            <!-- Title Input -->
            <div class="mb-4">
              <label for="title" class="block text-sm font-medium text-gray-700 mb-2">
                {{ t.materialize.taskTitleLabel }} <span class="text-red-500">*</span>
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

            <!-- Tags Input -->
            <div class="mt-4">
              <label for="tags" class="block text-sm font-medium text-gray-700 mb-2">
                Tags
              </label>
              <input
                id="tags"
                v-model="form.tagsInput"
                type="text"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500 bg-white text-gray-900"
                placeholder="Enter tags separated by commas (e.g., work, urgent, meeting)"
              />
              <p class="mt-1 text-xs text-gray-500">Separate tags with commas</p>
              <div v-if="parsedTags.length > 0" class="mt-2 flex flex-wrap gap-2">
                <span
                  v-for="(tag, index) in parsedTags"
                  :key="index"
                  class="inline-flex items-center px-2 py-1 rounded-md text-xs font-medium bg-blue-100 text-blue-800"
                >
                  {{ tag }}
                  <button
                    @click="removeTag(index)"
                    class="ml-1 text-blue-600 hover:text-blue-800"
                  >
                    ×
                  </button>
                </span>
              </div>
            </div>
          </div>

          <!-- AI Context (Read-only) -->
          <div v-if="enrichedDraft" class="pt-4 border-t bg-gray-50 -mx-6 px-6 py-4">
            <h4 class="text-xs font-medium text-gray-500 uppercase mb-3">AI Analysis Context</h4>
            <div class="grid grid-cols-2 gap-3 text-xs">
              <div v-if="enrichedDraft.task?.deadline_hint">
                <span class="text-gray-500">Deadline Hint:</span>
                <span class="ml-2 text-gray-700 font-medium">{{ enrichedDraft.task.deadline_hint }}</span>
              </div>
              <div v-if="enrichedDraft.confidence">
                <span class="text-gray-500">Confidence:</span>
                <span class="ml-2 text-gray-700 font-medium">{{ Math.round(enrichedDraft.confidence.score * 100) }}%</span>
              </div>
              <div v-if="enrichedDraft.metadata?.model">
                <span class="text-gray-500">Model:</span>
                <span class="ml-2 text-gray-700 font-medium">{{ enrichedDraft.metadata.model }}</span>
              </div>
              <div v-if="enrichedDraft.confidence?.reason">
                <span class="text-gray-500">Reason:</span>
                <span class="ml-2 text-gray-700">{{ enrichedDraft.confidence.reason }}</span>
              </div>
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
import type { InboxItem, EnrichedInboxTaskDraft } from '@/types/inbox';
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
  tagsInput: string;
}>({
  title: '',
  description: '',
  priority: 'medium',
  due_date: '',
  estimated_duration_minutes: null,
  tagsInput: ''
});

const errors = reactive({
  title: ''
});

// Computed property for enriched draft data
const enrichedDraft = computed<EnrichedInboxTaskDraft | null>(() => {
  if (!props.item?.task_draft_json) return null;
  try {
    const parsed = JSON.parse(props.item.task_draft_json);
    // Check if it's an EnrichedTaskDraft with nested task structure
    if (parsed.task) {
      return parsed as EnrichedInboxTaskDraft;
    }
    // Legacy format: wrap in enriched structure
    return { task: parsed } as EnrichedInboxTaskDraft;
  } catch {
    return null;
  }
});

// Watch for item changes to pre-fill form
watch(() => props.item, (newItem) => {
  if (newItem) {
    const draft = enrichedDraft.value?.task;
    
    // Pre-fill from draft or fallback to item text
    form.title = draft?.title || newItem.text;
    form.description = draft?.description || '';
    form.priority = (draft?.priority as TaskPriority) || 'medium';
    form.estimated_duration_minutes = draft?.estimated_duration_minutes || null;
    const draftTags = draft?.tags ? [...draft.tags] : [];
    form.tagsInput = draftTags.join(', ');
    
    if (draft?.due_date) {
      form.due_date = new Date(draft.due_date).toISOString().split('T')[0];
    } else {
      form.due_date = '';
    }
  }
}, { immediate: true });

const parsedTags = computed(() => {
  if (!form.tagsInput) {
    return [] as string[];
  }

  return form.tagsInput
    .split(',')
    .map(tag => tag.trim())
    .filter(tag => tag.length > 0);
});

// Remove tag by index
const removeTag = (index: number) => {
  const nextTags = [...parsedTags.value];
  nextTags.splice(index, 1);
  form.tagsInput = nextTags.join(', ');
};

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
    await inboxStore.materializeItem(props.item.id, {
      title: form.title.trim(),
      description: form.description.trim() || null,
      priority: form.priority,
      due_date: form.due_date ? new Date(form.due_date).toISOString() : null,
      estimated_duration_minutes: form.estimated_duration_minutes,
      tags: parsedTags.value.length > 0 ? parsedTags.value : null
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
  form.tagsInput = '';
  errors.title = '';
};

// Reset form when modal closes
watch(() => props.visible, (visible) => {
  if (!visible) {
    resetForm();
  }
});
</script>
