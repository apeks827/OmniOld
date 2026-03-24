import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { SuggestionsApi } from '../api/suggestions';
import type { Suggestion, SuggestionType, SuggestionStatus } from '../types/suggestion';

export const useSuggestionsStore = defineStore('suggestions', () => {
  const suggestions = ref<Suggestion[]>([]);
  const loading = ref(false);
  const error = ref<string | null>(null);

  // Getters
  const pendingSuggestions = computed(() => 
    suggestions.value.filter(s => s.status === 'pending')
  );

  const pendingCount = computed(() => pendingSuggestions.value.length);

  const getSuggestionsByType = computed(() => {
    return (type: SuggestionType) => suggestions.value.filter(s => s.type === type);
  });

  // Actions
  async function fetchSuggestions(status?: SuggestionStatus, type?: SuggestionType) {
    loading.value = true;
    error.value = null;
    try {
      const response = await SuggestionsApi.listSuggestions(status, type);
      suggestions.value = response.suggestions;
    } catch (e: any) {
      error.value = e.message || 'Failed to fetch suggestions';
      console.error(e);
    } finally {
      loading.value = false;
    }
  }

  async function acceptSuggestion(id: string) {
    loading.value = true;
    error.value = null;
    try {
      const updated = await SuggestionsApi.acceptSuggestion(id);
      const index = suggestions.value.findIndex(s => s.id === id);
      if (index !== -1) {
        suggestions.value[index] = updated;
      }
      return updated;
    } catch (e: any) {
      error.value = e.message || 'Failed to accept suggestion';
      console.error(e);
      throw e;
    } finally {
      loading.value = false;
    }
  }

  async function rejectSuggestion(id: string) {
    loading.value = true;
    error.value = null;
    try {
      const updated = await SuggestionsApi.rejectSuggestion(id);
      const index = suggestions.value.findIndex(s => s.id === id);
      if (index !== -1) {
        suggestions.value[index] = updated;
      }
      return updated;
    } catch (e: any) {
      error.value = e.message || 'Failed to reject suggestion';
      console.error(e);
      throw e;
    } finally {
      loading.value = false;
    }
  }

  async function deleteSuggestion(id: string) {
    loading.value = true;
    error.value = null;
    try {
      await SuggestionsApi.deleteSuggestion(id);
      suggestions.value = suggestions.value.filter(s => s.id !== id);
    } catch (e: any) {
      error.value = e.message || 'Failed to delete suggestion';
      console.error(e);
      throw e;
    } finally {
      loading.value = false;
    }
  }

  return {
    suggestions,
    loading,
    error,
    pendingSuggestions,
    pendingCount,
    getSuggestionsByType,
    fetchSuggestions,
    acceptSuggestion,
    rejectSuggestion,
    deleteSuggestion
  };
});
