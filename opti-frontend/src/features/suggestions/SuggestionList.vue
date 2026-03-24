<template>
  <div class="space-y-4">
    <div class="flex justify-between items-center mb-6">
      <h2 class="text-xl font-bold text-gray-900">AI Suggestions</h2>
      <div class="flex items-center gap-2">
        <span v-if="loading" class="text-sm text-gray-500">Loading...</span>
        <button 
          @click="loadSuggestions" 
          class="p-2 text-gray-400 hover:text-gray-500 rounded-full hover:bg-gray-100"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
          </svg>
        </button>
      </div>
    </div>

    <div v-if="error" class="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded relative">
      {{ error }}
    </div>

    <div v-if="suggestions.length === 0 && !loading" class="text-center py-12 text-gray-500">
      <p>No new suggestions at this time.</p>
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <SuggestionCard 
        v-for="suggestion in suggestions" 
        :key="suggestion.id" 
        :suggestion="suggestion"
        @accepted="handleAccept"
        @rejected="handleReject"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, computed } from 'vue';
import { useSuggestionsStore } from '../../stores/suggestions';
import SuggestionCard from './SuggestionCard.vue';

const store = useSuggestionsStore();

const suggestions = computed(() => store.pendingSuggestions);
const loading = computed(() => store.loading);
const error = computed(() => store.error);

async function loadSuggestions() {
  await store.fetchSuggestions('pending');
}

async function handleAccept(id: string) {
  try {
    await store.acceptSuggestion(id);
    // After accepting, we might want to trigger a refresh of tasks/calendar
    // depending on the suggestion type, but for now we just accept it
  } catch (error) {
    console.error('Failed to accept suggestion:', error);
  }
}

async function handleReject(id: string) {
  try {
    await store.rejectSuggestion(id);
  } catch (error) {
    console.error('Failed to reject suggestion:', error);
  }
}

onMounted(() => {
  loadSuggestions();
});
</script>
