<template>
  <div class="suggestion-card bg-white rounded-lg shadow-sm border border-gray-200 p-4">
    <div class="flex justify-between items-start mb-2">
      <div>
        <h3 class="text-lg font-semibold text-gray-900">{{ suggestion.title }}</h3>
        <div class="flex items-center gap-2 mt-1">
          <span 
            class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium"
            :class="typeBadgeClass"
          >
            {{ suggestion.type.replace('_', ' ') }}
          </span>
          <span 
            class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium"
            :class="priorityBadgeClass"
          >
            {{ suggestion.priority }}
          </span>
        </div>
      </div>
      <div class="flex gap-2">
        <button
          @click="acceptSuggestion"
          :disabled="loading"
          class="inline-flex items-center px-3 py-1 border border-transparent text-sm font-medium rounded-md text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50"
        >
          Accept
        </button>
        <button
          @click="rejectSuggestion"
          :disabled="loading"
          class="inline-flex items-center px-3 py-1 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-gray-500 disabled:opacity-50"
        >
          Reject
        </button>
      </div>
    </div>
    
    <p v-if="suggestion.description" class="text-gray-600 text-sm mb-3">
      {{ suggestion.description }}
    </p>
    
    <div class="flex justify-between items-center text-xs text-gray-500">
      <span>{{ formatDate(suggestion.created_at) }}</span>
      <span class="capitalize">{{ suggestion.status }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import type { Suggestion } from '../../types/suggestion';

interface Props {
  suggestion: Suggestion;
}

const props = defineProps<Props>();
const loading = ref(false);

const emit = defineEmits<{
  accepted: [id: string];
  rejected: [id: string];
}>();

const typeBadgeClass = computed(() => {
  const classes = {
    task: 'bg-blue-100 text-blue-800',
    calendar_slot: 'bg-purple-100 text-purple-800',
    priority_recommendation: 'bg-yellow-100 text-yellow-800',
    deadline_reminder: 'bg-red-100 text-red-800'
  };
  return classes[props.suggestion.type];
});

const priorityBadgeClass = computed(() => {
  const classes = {
    low: 'bg-gray-100 text-gray-800',
    medium: 'bg-green-100 text-green-800',
    high: 'bg-orange-100 text-orange-800',
    urgent: 'bg-red-100 text-red-800'
  };
  return classes[props.suggestion.priority];
});

function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  });
}

async function acceptSuggestion() {
  if (loading.value) return;
  loading.value = true;
  try {
    emit('accepted', props.suggestion.id);
  } finally {
    loading.value = false;
  }
}

async function rejectSuggestion() {
  if (loading.value) return;
  loading.value = true;
  try {
    emit('rejected', props.suggestion.id);
  } finally {
    loading.value = false;
  }
}
</script>
