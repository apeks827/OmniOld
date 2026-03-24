<template>
  <div class="flex flex-col gap-4 rounded-[28px] bg-white/72 p-5 shadow-[0_20px_60px_rgba(15,23,42,0.08)] ring-1 ring-black/5 backdrop-blur-xl dark:bg-slate-900/80 dark:ring-white/10 sm:flex-row sm:items-center sm:justify-between">
    <div class="flex flex-wrap items-center gap-3">
      <label class="text-sm font-medium text-slate-500 dark:text-slate-400">Status</label>
      <select
        v-model="localStatus"
        @change="onFiltersChange"
        class="rounded-2xl border border-white/70 bg-white/80 px-4 py-2.5 text-sm text-slate-700 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-slate-200"
      >
        <option value="all">All</option>
        <option value="active">Active</option>
        <option value="completed">Completed</option>
      </select>
    </div>

    <div class="flex flex-wrap items-center gap-3">
      <label class="text-sm font-medium text-slate-500 dark:text-slate-400">Sort</label>
      <select
        v-model="localField"
        @change="onSortChange"
        class="rounded-2xl border border-white/70 bg-white/80 px-4 py-2.5 text-sm text-slate-700 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-slate-200"
      >
        <option value="created_at">Created</option>
        <option value="title">Title</option>
        <option value="priority">Priority</option>
        <option value="status">Status</option>
      </select>
      <select
        v-model="localOrder"
        @change="onSortChange"
        class="rounded-2xl border border-white/70 bg-white/80 px-4 py-2.5 text-sm text-slate-700 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950/80 dark:text-slate-200"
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

watch(filters, (v) => {
  localStatus.value = v.status
}, { deep: true })

watch(sort, (v) => {
  localField.value = v.field
  localOrder.value = v.order
}, { deep: true })

function onFiltersChange() {
  taskStore.setFilters({ status: localStatus.value })
}

function onSortChange() {
  taskStore.setSort({ field: localField.value, order: localOrder.value })
}
</script>
