<template>
  <div v-if="visible" class="fixed inset-0 z-50 overflow-y-auto">
    <!-- Backdrop -->
    <div class="fixed inset-0 bg-black bg-opacity-50 transition-opacity" @click="closeModal"></div>
    
    <!-- Modal -->
    <div class="flex min-h-full items-center justify-center p-4">
      <div class="relative bg-white rounded-lg shadow-xl w-full max-w-2xl">
        <!-- Header -->
        <div class="flex items-center justify-between p-6 border-b">
          <h3 class="text-lg font-medium text-gray-900">Create Task from Inbox</h3>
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
              Original Text
            </label>
            <div class="p-3 bg-gray-50 rounded border text-sm text-gray-600">
              {{ item?.text || 'No text available' }}
            </div>
          </div>

          <!-- Parsed Draft Data -->
          <div v-if="parsedDraft" class="border-l-4 border-blue-500 pl-4">
            <h4 class="text-sm font-medium text-gray-900 mb-3">AI-Generated Draft</h4>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <div>
                <label class="block text-xs font-medium text-gray-500 mb-1">Suggested Title</label>
                <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded">{{ parsedDraft.title }}</p>
              </div>
              <div>
                <label class="block text-xs font-medium text-gray-500 mb-1">Suggested Priority</label>
                <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded capitalize">{{ parsedDraft.priority }}</p>
              </div>
              <div v-if="parsedDraft.due_date">
                <label class="block text-xs font-medium text-gray-500 mb-1">Suggested Due Date</label>
                <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded">{{ formatDate(parsedDraft.due_date) }}</p>
              </div>
              <div>
                <label class="block text-xs font-medium text-gray-500 mb-1">Status</label>
                <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded">Pending</p>
              </div>
            </div>
            <div v-if="parsedDraft.description">
              <label class="block text-xs font-medium text-gray-500 mb-1">Suggested Description</label>
              <p class="text-sm text-gray-900 bg-blue-50 p-2 rounded">{{ parsedDraft.description }}</p>
            </div>
          </div>

          <!-- Editable Form Fields -->
          <div class="pt-4 border-t">
            <h4 class="text-sm font-medium text-gray-900 mb-3">Edit Task Details</h4>
            
            <!-- Title Input -->
            <div class="mb-4">
              <label for="title" class="block text-sm font-medium text-gray-700 mb-2">
                Task Title *
              </label>
              <input
                id="title"
                v-model="form.title"
                type="text"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                placeholder="Enter task title"
                required
              />
              <p v-if="errors.title" class="mt-1 text-sm text-red-600">{{ errors.title }}</p>
            </div>

            <!-- Description Input -->
            <div class="mb-4">
              <label for="description" class="block text-sm font-medium text-gray-700 mb-2">
                Description
              </label>
              <textarea
                id="description"
                v-model="form.description"
                rows="3"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                placeholder="Optional task description"
              ></textarea>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <!-- Priority Select -->
              <div>
                <label for="priority" class="block text-sm font-medium text-gray-700 mb-2">
                  Priority
                </label>
                <select
                  id="priority"
                  v-model="form.priority"
                  class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="urgent">Urgent</option>
                </select>
              </div>

              <!-- Due Date Input -->
              <div>
                <label for="due_date" class="block text-sm font-medium text-gray-700 mb-2">
                  Due Date
                </label>
                <input
                  id="due_date"
                  v-model="form.due_date"
                  type="date"
                  class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                />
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
            Cancel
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
            <span>{{ loading ? 'Creating...' : 'Accept & Create Task' }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, watch, computed } from 'vue';
import { useInboxStore } from '@/stores/inbox';
import { useTasksStore } from '@/stores/tasks';
import type { InboxItem } from '@/types/inbox';
import type { TaskPriority } from '@/types/task';

const props = defineProps<{
  visible: boolean;
  item: InboxItem | null;
}>();

const emit = defineEmits(['close', 'created']);

const inboxStore = useInboxStore();
const tasksStore = useTasksStore();

const loading = ref(false);
const form = reactive<{
  title: string;
  description: string;
  priority: TaskPriority;
  due_date: string;
}>({
  title: '',
  description: '',
  priority: 'medium',
  due_date: ''
});

const errors = reactive({
  title: ''
});

// Computed property for parsed draft data
const parsedDraft = computed(() => {
  if (!props.item?.task_draft_json) return null;
  try {
    return JSON.parse(props.item.task_draft_json);
  } catch {
    return null;
  }
});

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
    errors.title = 'Title is required';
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
  
  loading.value = true;
  
  try {
    // Create the task using the tasks store
    const createdTask = await tasksStore.createTask({
      title: form.title.trim(),
      description: form.description.trim() || null,
      priority: form.priority,
      due_date: form.due_date ? new Date(form.due_date).toISOString() : null
    });

    // If we have an inbox item, mark it as materialized
    if (props.item && createdTask) {
      await inboxStore.materializeItem(props.item.id);
    }

    // Reset form and close modal
    resetForm();
    emit('created');
    closeModal();
  } catch (error) {
    console.error('Failed to create task:', error);
    // We might want to show an error message to the user here
  } finally {
    loading.value = false;
  }
};

const resetForm = () => {
  form.title = '';
  form.description = '';
  form.priority = 'medium';
  form.due_date = '';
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