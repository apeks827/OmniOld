import { defineStore } from 'pinia';
import type { InboxItem } from '@/types/inbox';
import { inboxApi } from '@/api/inbox';
import apiClient from '@/api/client';

interface InboxState {
  items: InboxItem[];
  selectedIds: Set<string>;
  loading: boolean;
  bulkActionInProgress: boolean;
  bulkActionType: 'delete' | 'materialize' | 'enrich' | null;
  error: string | null;
  activeOperations: Set<string>; // Track items being actively updated
}

export const useInboxStore = defineStore('inbox', {
  state: (): InboxState => ({
    items: [],
    selectedIds: new Set<string>(),
    loading: false,
    bulkActionInProgress: false,
    bulkActionType: null,
    error: null,
    activeOperations: new Set<string>()
  }),

  getters: {
    capturedItems: (state) => state.items.filter(item => item.status === 'captured'),
    enrichingItems: (state) => state.items.filter(item => item.status === 'enriching'),
    enrichedItems: (state) => state.items.filter(item => item.status === 'enriched'),
    materializedItems: (state) => state.items.filter(item => item.status === 'materialized' || item.status === 'auto_materialized'),
    failedItems: (state) => state.items.filter(item => item.status === 'failed'),
    selectedCount: (state) => state.selectedIds.size,
    isSelected: (state) => (id: string) => state.selectedIds.has(id),
    allVisibleSelected: (state) => {
      const visibleItems = state.items.filter(item => item.status !== 'materialized' && item.status !== 'auto_materialized' && item.status !== 'discarded');
      return visibleItems.length > 0 && visibleItems.every(item => state.selectedIds.has(item.id));
    }
  },

  actions: {
    async fetchInboxItems() {
      this.loading = true;
      this.error = null;

      try {
        const response = await apiClient.get('/api/v1/inbox');
        const serverItems = (response.data.items || []) as InboxItem[];
        const activeIds = new Set(this.activeOperations);
        const localItemsById = new Map(this.items.map(item => [item.id, item]));
        const dedupedItems: InboxItem[] = [];
        const seen = new Set<string>();

        for (const serverItem of serverItems) {
          if (seen.has(serverItem.id)) {
            continue;
          }

          seen.add(serverItem.id);
          dedupedItems.push(activeIds.has(serverItem.id)
            ? (localItemsById.get(serverItem.id) ?? serverItem)
            : serverItem);
        }

        this.items = dedupedItems;

        const availableIds = new Set(this.items.map(item => item.id));
        this.selectedIds = new Set([...this.selectedIds].filter(id => availableIds.has(id)));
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
      if (this.activeOperations.has(id)) {
        return;
      }

      this.activeOperations.add(id);

      const itemIndex = this.items.findIndex(item => item.id === id);
      if (itemIndex === -1) {
        this.activeOperations.delete(id);
        return;
      }

      const originalStatus = this.items[itemIndex].status;
      this.items[itemIndex].status = 'enriching';

      try {
        const result = await inboxApi.enrichItem(id);
        if (result.error) {
          throw new Error(result.error.message || 'Enrichment failed');
        }

        await this.refreshItem(id);
      } catch (error) {
        this.items[itemIndex].status = originalStatus;
        this.error = error instanceof Error ? error.message : 'Failed to enrich item';
        console.error('Error enriching item:', error);
        throw error;
      } finally {
        this.activeOperations.delete(id);
      }
    },

    async reEnrichItem(id: string) {
      // Prevent concurrent operations on the same item
      if (this.activeOperations.has(id)) {
        return;
      }
      
      this.activeOperations.add(id);
      
      const itemIndex = this.items.findIndex(item => item.id === id);
      if (itemIndex === -1) {
        this.activeOperations.delete(id);
        return;
      }

      const originalStatus = this.items[itemIndex].status;
      this.items[itemIndex].status = 'enriching';

      try {
        const result = await inboxApi.forceEnrichItem(id);
        if (result.error) {
          throw new Error(result.error.message || 'Force enrichment failed');
        }

        await this.refreshItem(id);
      } catch (error) {
        this.items[itemIndex].status = originalStatus;
        this.error = error instanceof Error ? error.message : 'Failed to force enrich item';
        console.error('Error force enriching item:', error);
        throw error;
      } finally {
        this.activeOperations.delete(id);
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

        this.items[itemIndex].status = 'materialized';
        this.selectedIds.delete(id);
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

        this.items.splice(itemIndex, 1);
        this.selectedIds.delete(id);
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to discard item';
        console.error('Error discarding item:', error);
        throw error;
      }
    },

    async refreshItem(id: string) {
      try {
        const response = await apiClient.get(`/api/v1/inbox/${id}`);
        const updatedItem = response.data as InboxItem;

        const itemIndex = this.items.findIndex(item => item.id === id);
        if (itemIndex !== -1) {
          this.items.splice(itemIndex, 1, updatedItem);
        }
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to refresh item';
        console.error('Error refreshing item:', error);
      }
    },

    clearError() {
      this.error = null;
    },

    toggleSelection(id: string) {
      if (this.selectedIds.has(id)) {
        this.selectedIds.delete(id);
      } else {
        this.selectedIds.add(id);
      }
      this.selectedIds = new Set(this.selectedIds);
    },

    selectAll() {
      this.items.forEach(item => {
        if (item.status !== 'materialized' && item.status !== 'auto_materialized' && item.status !== 'discarded') {
          this.selectedIds.add(item.id);
        }
      });
      this.selectedIds = new Set(this.selectedIds);
    },

    clearSelection() {
      this.selectedIds = new Set();
    },

    async bulkDelete(ids: string[]) {
      this.bulkActionInProgress = true;
      this.bulkActionType = 'delete';
      this.error = null;

      try {
        const result = await inboxApi.bulkDelete(ids);
        if (result.error) {
          throw new Error(result.error.message || 'Bulk delete failed');
        }

        if (result.data) {
          this.items = this.items.filter(item => !result.data!.deleted.includes(item.id));
          result.data.deleted.forEach(id => this.selectedIds.delete(id));
          this.selectedIds = new Set(this.selectedIds);
          return result.data;
        }
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to delete items';
        console.error('Error in bulk delete:', error);
        throw error;
      } finally {
        this.bulkActionInProgress = false;
        this.bulkActionType = null;
      }
    },

    async bulkMaterialize(ids: string[]) {
      this.bulkActionInProgress = true;
      this.bulkActionType = 'materialize';
      this.error = null;

      try {
        const result = await inboxApi.bulkMaterialize(ids);
        if (result.error) {
          throw new Error(result.error.message || 'Bulk materialize failed');
        }

        if (result.data) {
          const succeededIds = result.data.materialized.map(m => m.inbox_id);
          this.items = this.items.filter(item => !succeededIds.includes(item.id));
          succeededIds.forEach(id => this.selectedIds.delete(id));
          this.selectedIds = new Set(this.selectedIds);
          return result.data;
        }
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to materialize items';
        console.error('Error in bulk materialize:', error);
        throw error;
      } finally {
        this.bulkActionInProgress = false;
        this.bulkActionType = null;
      }
    },

    async bulkEnrich(ids: string[]) {
      this.bulkActionInProgress = true;
      this.bulkActionType = 'enrich';
      this.error = null;

      ids.forEach(id => {
        const index = this.items.findIndex(item => item.id === id);
        if (index !== -1) {
          this.items[index].status = 'enriching';
        }
      });

      try {
        const result = await inboxApi.forceBulkEnrich(ids);
        if (result.error) {
          throw new Error(result.error.message || 'Bulk force enrich failed');
        }

        if (result.data) {
          result.data.enriched.forEach(enrichedItem => {
            const itemIndex = this.items.findIndex(item => item.id === enrichedItem.id);
            if (itemIndex !== -1) {
              this.items[itemIndex].task_draft_json = JSON.stringify(enrichedItem.task_draft_json);
              this.items[itemIndex].status = 'enriched';
              this.items[itemIndex].updated_at = new Date().toISOString();
            }
          });

          result.data.failed.forEach(failedItem => {
            const itemIndex = this.items.findIndex(item => item.id === failedItem.id);
            if (itemIndex !== -1) {
              this.items[itemIndex].status = 'failed';
            }
          });

          ids.forEach(id => this.selectedIds.delete(id));
          this.selectedIds = new Set(this.selectedIds);
          return result.data;
        }
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Failed to force enrich items';
        console.error('Error in bulk force enrich:', error);
        throw error;
      } finally {
        this.bulkActionInProgress = false;
        this.bulkActionType = null;
      }
    }
  }
});