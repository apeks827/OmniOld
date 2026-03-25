<template>
  <div
    class="p-4 bg-white rounded-lg shadow-sm border cursor-pointer transition-all duration-200"
    :class="{
      'opacity-50 scale-95': isDragging,
      'hover:shadow-md hover:border-blue-300': !isDragging,
      'cursor-grabbing': isDragging,
      'cursor-grab': !isDragging
    }"
    draggable="true"
    @dragstart="handleDragStart"
    @dragend="handleDragEnd"
    @click="$emit('click', task)"
  >
    <div class="flex items-start justify-between gap-3">
      <div class="flex-1 min-w-0">
        <!-- Priority indicator and title -->
        <div class="flex items-center gap-2 mb-2">
          <span
            class="w-2 h-2 rounded-full flex-shrink-0"
            :class="priorityClasses[task.priority]"
            :title="`Priority: ${task.priority}`"
          ></span>
          <h3 class="text-sm font-medium text-gray-900 truncate">
            {{ task.title }}
          </h3>
        </div>
        
        <!-- Description -->
        <p v-if="task.description" class="text-xs text-gray-500 line-clamp-2 mb-3">
          {{ task.description }}
        </p>
        
        <!-- Metadata badges -->
        <div class="flex flex-wrap items-center gap-2 text-xs">
          <!-- Due date badge -->
          <span
            v-if="task.due_date"
            class="inline-flex items-center gap-1 px-2 py-1 rounded"
            :class="getDueDateClasses(task.due_date)"
          >
            <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            {{ formatDueDate(task.due_date) }}
          </span>
          
          <!-- Priority badge -->
          <span
            class="inline-flex items-center px-2 py-1 rounded text-xs font-medium capitalize"
            :class="priorityBadgeClasses[task.priority]"
          >
            {{ task.priority }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import type { Task } from '@/types/task';

const props = defineProps<{
  task: Task;
  isDragging?: boolean;
}>();

const emit = defineEmits<{
  (e: 'drag-start', task: Task): void;
  (e: 'click', task: Task): void;
}>();

const localDragging = ref(false);

// Priority dot colors
const priorityClasses = {
  low: 'bg-green-500',
  medium: 'bg-yellow-500',
  high: 'bg-orange-500',
  urgent: 'bg-red-500'
};

// Priority badge colors
const priorityBadgeClasses = {
  low: 'bg-green-100 text-green-800',
  medium: 'bg-yellow-100 text-yellow-800',
  high: 'bg-orange-100 text-orange-800',
  urgent: 'bg-red-100 text-red-800'
};

// Drag handlers
const handleDragStart = (event: DragEvent) => {
  localDragging.value = true;
  emit('drag-start', props.task);
  
  // Set drag data
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move';
    event.dataTransfer.setData('text/plain', props.task.id);
  }
};

const handleDragEnd = () => {
  localDragging.value = false;
};

// Date formatting and styling
const formatDueDate = (dateString: string): string => {
  const date = new Date(dateString);
  const now = new Date();
  const diffTime = date.getTime() - now.getTime();
  const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
  
  if (diffDays < 0) {
    return `${Math.abs(diffDays)}d overdue`;
  } else if (diffDays === 0) {
    return 'Today';
  } else if (diffDays === 1) {
    return 'Tomorrow';
  } else if (diffDays <= 7) {
    return `${diffDays}d`;
  } else {
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  }
};

const getDueDateClasses = (dateString: string): string => {
  const date = new Date(dateString);
  const now = new Date();
  const diffTime = date.getTime() - now.getTime();
  const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
  
  if (diffDays < 0) {
    return 'bg-red-100 text-red-800'; // Overdue
  } else if (diffDays === 0) {
    return 'bg-orange-100 text-orange-800'; // Due today
  } else if (diffDays <= 3) {
    return 'bg-yellow-100 text-yellow-800'; // Due soon
  } else {
    return 'bg-gray-100 text-gray-700'; // Normal
  }
};
</script>
