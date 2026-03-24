<template>
  <div class="flex flex-col gap-4 rounded-lg bg-white p-4 shadow dark:bg-gray-800 sm:flex-row sm:items-center sm:justify-between">
    <div class="flex items-center gap-2">
      <label class="text-sm font-medium text-gray-700 dark:text-gray-300">Status:</label>
      <select
        v-model="localStatus"
        @change="onFiltersChange"
        class="rounded border px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value="all">All</option>
        <option value="active">Active</option>
        <option value="completed">Completed</option>
      </select>
    </div>

    <div class="flex items-center gap-2">
      <label class="text-sm font-medium text-gray-700 dark:text-gray-300">Sort by:</label>
      <select
        v-model="localField"
        @change="onSortChange"
        class="rounded border px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value="created_at">Created</option>
        <option value="title">Title</option>
        <option value="priority">Priority</option>
        <option value="status">Status</option>
      </select>
      <select
        v-model="localOrder"
        @change="onSortChange"
        class="rounded border px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value="asc">Ascending</option>
        <option value="desc">Descending</option>
      </select>
    </div>

    <div class="flex items-center gap-2">
      <button
        @click="emit('open-create-modal')"
        class="rounded bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        New Task
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useTaskStore } from '../stores/tasks'

const emit = defineEmits<{ (e: 'open-create-modal'): void }>()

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
