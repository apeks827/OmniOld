<template>
  <div class="bg-white rounded-lg shadow-sm border">
    <div class="px-6 py-4 border-b">
      <h2 class="text-lg font-medium text-gray-900">
        {{ isEditing ? 'Edit Task' : 'New Task' }}
      </h2>
    </div>

    <form class="p-6 space-y-4" @submit.prevent="handleSubmit">
      <div>
        <label for="title" class="block text-sm font-medium text-gray-700">Title</label>
        <input
          id="title"
          v-model="form.title"
          type="text"
          required
          class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          placeholder="What needs to be done?"
        />
      </div>

      <div>
        <label for="description" class="block text-sm font-medium text-gray-700">Description</label>
        <textarea
          id="description"
          v-model="form.description"
          rows="4"
          class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          placeholder="Optional details..."
        />
      </div>

      <div class="grid grid-cols-2 gap-4">
        <div>
          <label for="status" class="block text-sm font-medium text-gray-700">Status</label>
          <select
            id="status"
            v-model="form.status"
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          >
            <option value="pending">Pending</option>
            <option value="in_progress">In Progress</option>
            <option value="completed">Completed</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </div>

        <div>
          <label for="priority" class="block text-sm font-medium text-gray-700">Priority</label>
          <select
            id="priority"
            v-model="form.priority"
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </select>
        </div>
      </div>

      <div>
        <label for="due_date" class="block text-sm font-medium text-gray-700">Due Date</label>
        <input
          id="due_date"
          v-model="form.due_date"
          type="datetime-local"
          class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
        />
      </div>

      <div>
        <label for="estimated_duration" class="block text-sm font-medium text-gray-700">Duration (minutes)</label>
        <input
          id="estimated_duration"
          v-model.number="form.estimated_duration_minutes"
          type="number"
          min="5"
          max="1440"
          step="5"
          class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          placeholder="e.g., 30, 60, 90"
        />
      </div>

      <div class="flex items-center gap-3 pt-4">
        <button
          type="submit"
          class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
          :disabled="loading"
        >
          {{ isEditing ? 'Update Task' : 'Create Task' }}
        </button>

        <button
          v-if="isEditing"
          type="button"
          @click="resetForm"
          class="px-4 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 transition-colors"
        >
          Cancel
        </button>
      </div>
    </form>
  </div>
</template>

<script setup lang="ts">
import { reactive, computed, watch } from 'vue';
import { useTasksStore } from '@/stores/tasks';
import type { TaskCreate, TaskUpdate } from '@/types/task';

const tasksStore = useTasksStore();

const loading = computed(() => tasksStore.loading);
const currentTask = computed(() => tasksStore.currentTask);
const isEditing = computed(() => !!currentTask.value);

const getInitialForm = () => ({
  title: '',
  description: '',
  status: 'pending' as const,
  priority: 'medium' as const,
  due_date: '',
  estimated_duration_minutes: null as number | null
});

const form = reactive(getInitialForm());

watch(
  currentTask,
  (task) => {
    if (task) {
      Object.assign(form, {
        title: task.title,
        description: task.description ?? '',
        status: task.status,
        priority: task.priority,
        due_date: task.due_date ? toDateTimeLocal(task.due_date) : '',
        estimated_duration_minutes: task.estimated_duration_minutes ?? null
      });
    } else {
      Object.assign(form, getInitialForm());
    }
  },
  { immediate: true }
);

function toDateTimeLocal(value: string): string {
  const date = new Date(value);
  const offset = date.getTimezoneOffset();
  const local = new Date(date.getTime() - offset * 60_000);
  return local.toISOString().slice(0, 16);
}

function normalizeDueDate(value: string): string | null {
  if (!value) return null;
  return new Date(value).toISOString();
}

async function handleSubmit() {
  if (isEditing.value && currentTask.value) {
    const payload: Partial<TaskUpdate> = {
      title: form.title.trim(),
      description: form.description.trim() || null,
      status: form.status,
      priority: form.priority,
      due_date: normalizeDueDate(form.due_date),
      estimated_duration_minutes: form.estimated_duration_minutes
    };

    const updated = await tasksStore.updateTask(currentTask.value.id, payload);
    if (updated) {
      tasksStore.currentTask = updated;
    }
    return;
  }

  const payload: TaskCreate = {
    title: form.title.trim(),
    description: form.description.trim() || null,
    status: form.status,
    priority: form.priority,
    due_date: normalizeDueDate(form.due_date),
    estimated_duration_minutes: form.estimated_duration_minutes
  };

  const created = await tasksStore.createTask(payload);
  if (created) {
    tasksStore.currentTask = created;
    Object.assign(form, getInitialForm());
  }
}

function resetForm() {
  tasksStore.currentTask = null;
}
</script>