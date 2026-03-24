<template>
  <div class="rounded-[32px] bg-white/72 p-6 shadow-[0_24px_80px_rgba(15,23,42,0.10)] ring-1 ring-black/5 backdrop-blur-xl dark:bg-slate-900/80 dark:ring-white/10">
    <div class="mb-5 flex items-center justify-between">
      <div>
        <h2 class="text-2xl font-semibold tracking-tight text-slate-950 dark:text-white">Recent Tasks</h2>
        <p class="mt-1 text-sm text-slate-500 dark:text-slate-400">A quick read on what is active right now.</p>
      </div>
    </div>

    <div v-if="loading" class="py-10 text-center text-sm text-slate-500 dark:text-slate-400">
      Loading tasks...
    </div>

    <div v-else-if="tasks.length === 0" class="py-10 text-center text-sm text-slate-500 dark:text-slate-400">
      No tasks yet. Create your first task above.
    </div>

    <div v-else class="space-y-3">
      <TaskItem
        v-for="task in tasks"
        :key="task.id"
        :task="task"
        @complete="$emit('complete', task.id)"
        @delete="$emit('delete', task.id)"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Task } from '../types'
import TaskItem from './TaskItem.vue'

defineProps<{
  tasks: Task[]
  loading: boolean
}>()

defineEmits(['complete', 'delete'])
</script>
