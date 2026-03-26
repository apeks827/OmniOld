import { defineStore } from 'pinia';
import type { InboxItem } from '@/types/inbox';
import { inboxApi } from '@/api/inbox';
import apiClient from '@/api/client';

interface InboxState {
  items: InboxItem[];
  loading: boolean;
  error: string | null;
}

export const useInboxStore = defineStore('inbox', {
  state: (): InboxState => ({
    items: [],
    loading: false,
    error: null
  }),

  getters: {
    capturedItems: (state) => state.items.filter(item => item.status === 'captured'),
    enrichingItems: (state) => state.items.filter(item => item.status === 'enriching'),
    enrichedItems: (state) => state.items.filter(item => item.status === 'enriched'),
    materializedItems: (state) => state.items.filter(item => item.status === 'materialized' || item.status === 'auto_materialized'),
    failedItems: (state) => state.items.filter(item => item.status === 'failed')
  },

  actions: {
    async fetchInboxItems() {
      this.loading = true;
      this.error = null;
      
      try {
        const response = await apiClient.get('/api/v1/inbox');
        this.items = response.data.items || [];
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to fetch inbox items';
        console.error('Error fetching inbox items:', error);
      } finally {
        this.loading = false;
      }
    },

    async captureItem(text: string) {
      this.loading = true;
      this.error = null;
      
      try {
        const result = await inboxApi.captureTask(text);
        if (result.error) {
          throw new Error(result.error.message || 'Capture failed');
        }
        
        // Add the new item to the list (optimistic update)
        if (result.data) {
          const newItem: InboxItem = {
            id: result.data.id,
            text,
            source: 'web_ui_capture',
            status: 'captured',
            task_draft_json: null,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString()
          };
          this.items.unshift(newItem);
        }
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to capture item';
        console.error('Error capturing item:', error);
        throw error;
      } finally {
        this.loading = false;
      }
    },

    async enrichItem(id: string) {
      const itemIndex = this.items.findIndex(item => item.id === id);
      if (itemIndex === -1) return;
      
      // Optimistic update
      const originalStatus = this.items[itemIndex].status;
      this.items[itemIndex].status = 'enriching';
      
      try {
        const result = await inboxApi.enrichItem(id);
        if (result.error) {
          throw new Error(result.error.message || 'Enrichment failed');
        }
        
        // Update item status to enriched
        this.items[itemIndex].status = 'enriched';
      } catch (error) {
        // Revert on error
        this.items[itemIndex].status = originalStatus;
        this.error = error instanceof Error ? error.message : 'Failed to enrich item';
        console.error('Error enriching item:', error);
        throw error;
      }
    },

    async materializeItem(id: string, overrides: Record<string, any>) {
      const itemIndex = this.items.findIndex(item => item.id === id);
      if (itemIndex === -1) return;
      
      try {
        const result = await inboxApi.materializeItem(id, overrides);
        if (result.error) {
          throw new Error(result.error.message || 'Materialization failed');
        }
        
        // Update item status to materialized
        this.items[itemIndex].status = 'materialized';
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to materialize item';
        console.error('Error materializing item:', error);
        throw error;
      }
    },

    async discardItem(id: string) {
      const itemIndex = this.items.findIndex(item => item.id === id);
      if (itemIndex === -1) return;
      
      try {
        const result = await inboxApi.discardItem(id);
        if (result.error) {
          throw new Error(result.error.message || 'Discard failed');
        }
        
        // Remove item from the list (since discarded items are filtered out by default)
        this.items.splice(itemIndex, 1);
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to discard item';
        console.error('Error discarding item:', error);
        throw error;
      }
    },

    async refreshItem(id: string) {
      try {
        const response = await fetch(`/api/v1/inbox/${id}`);
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        const updatedItem = await response.json();
        
        const itemIndex = this.items.findIndex(item => item.id === id);
        if (itemIndex !== -1) {
          this.items[itemIndex] = updatedItem;
        }
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to refresh item';
        console.error('Error refreshing item:', error);
      }
    },

    clearError() {
      this.error = null;
    }
  }
});