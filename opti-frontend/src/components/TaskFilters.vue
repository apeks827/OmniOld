<template>
  <div class="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:flex-row sm:items-center sm:justify-between">
    <div class="flex items-center gap-2">
      <label class="text-sm font-medium text-slate-700 dark:text-slate-300">Status:</label>
      <select
        v-model="localStatus"
        @change="onFiltersChange"
        class="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
      >
        <option value="all">All</option>
        <option value="active">Active</option>
        <option value="completed">Completed</option>
      </select>
    </div>

    <div class="flex items-center gap-2">
      <label class="text-sm font-medium text-slate-700 dark:text-slate-300">Sort by:</label>
      <select
        v-model="localField"
        @change="onSortChange"
        class="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
      >
        <option value="created_at">Created</option>
        <option value="title">Title</option>
        <option value="priority">Priority</option>
        <option value="status">Status</option>
      </select>
      <select
        v-model="localOrder"
        @change="onSortChange"
        class="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
      >
        <option value="asc">Ascending</option>
        <option value="desc">Descending</option>
      </select>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useTaskStore } from '../stores/tasks'

const taskStore = useTaskStore()
const { filters, sort } = storeToRefs(taskStore)

const localStatus = ref(filters.value.status)
const localField = ref(sort.value.field)
const localOrder = ref(sort.value.order)

watch(
  filters,
  (v) => {
    localStatus.value = v.status
  },
  { deep: true },
)

watch(
  sort,
  (v) => {
    localField.value = v.field
    localOrder.value = v.order
  },
  { deep: true },
)

function onFiltersChange() {
  taskStore.setFilters({ status: localStatus.value })
}

function onSortChange() {
  taskStore.setSort({ field: localField.value, order: localOrder.value })
}
</script>
