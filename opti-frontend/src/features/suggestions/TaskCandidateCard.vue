<template>
  <div class="task-card bg-white rounded-lg shadow-sm border border-gray-200 p-4">
    <div class="flex justify-between items-start mb-2 gap-4">
      <div class="min-w-0 flex-1">
        <h3 class="text-lg font-semibold text-gray-900">{{ candidate.text }}</h3>
        <div class="flex items-center gap-2 mt-1 flex-wrap">
          <span
            class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium"
            :class="priorityBadgeClass"
          >
            {{ priorityLabel }}
          </span>
          <span
            class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium"
            :class="statusBadgeClass"
          >
            {{ statusLabel }}
          </span>
          <router-link
            v-if="candidate.materialized_task_id"
            :to="`/tasks?task=${candidate.materialized_task_id}`"
            class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800 hover:bg-blue-200 transition-colors"
          >
            {{ t.suggestions.viewTask }}
          </router-link>
        </div>
        <p class="text-gray-600 text-sm mt-2">
          {{ candidate.reason_summary }}
        </p>
      </div>
      <div class="flex gap-2 shrink-0">
        <button
          v-if="candidate.status === 'pending'"
          @click="acceptCandidate"
          :disabled="loading"
          class="inline-flex items-center px-3 py-1 border border-transparent text-sm font-medium rounded-md text-white bg-green-600 hover:bg-green-700 disabled:opacity-50"
        >
          {{ t.suggestions.accept }}
        </button>
        <button
          v-if="candidate.status === 'pending'"
          @click="dismissCandidate"
          :disabled="loading"
          class="inline-flex items-center px-3 py-1 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
        >
          {{ t.suggestions.dismiss }}
        </button>
      </div>
    </div>

    <div class="flex justify-between items-center text-xs text-gray-500 mt-3">
      <span>{{ formatDate(candidate.created_at) }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useSuggestionsStore } from '@/stores/suggestions'
import { useLanguage } from '@/composables/useLanguage'
import type { TaskCandidate, TaskPriority, SuggestionStatus } from '@/types/suggestion'

interface Props {
  candidate: TaskCandidate
}

const props = defineProps<Props>()
const emit = defineEmits<{
  accepted: [payload: { taskId: string; title: string; duplicateWarning?: { detected: boolean; similar_tasks: { id: string; title: string; created_at: string; similarity_score: number }[] } | null; placementRecommendation?: TaskCandidate['placement_json'] }]
  failed: [payload: { candidateId: string; title: string; message: string }]
}>()
const suggestionsStore = useSuggestionsStore()
const { t } = useLanguage()
const loading = ref(false)

const priorityBadgeClass = computed(() => {
  const classes: Record<TaskPriority, string> = {
    low: 'bg-gray-100 text-gray-800',
    medium: 'bg-green-100 text-green-800',
    high: 'bg-orange-100 text-orange-800'
  }
  return classes[props.candidate.priority]
})

const statusBadgeClass = computed(() => {
  const classes: Record<SuggestionStatus, string> = {
    pending: 'bg-gray-100 text-gray-800',
    accepted: 'bg-green-100 text-green-800',
    dismissed: 'bg-red-100 text-red-800'
  }
  return classes[props.candidate.status]
})

const priorityLabel = computed(() => t.value.suggestions.priority[props.candidate.priority])

const statusLabel = computed(() => {
  const labels: Record<SuggestionStatus, string> = {
    pending: t.value.suggestions.pending,
    accepted: t.value.suggestions.accepted,
    dismissed: t.value.suggestions.dismissed
  }
  return labels[props.candidate.status]
})

function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  })
}

async function acceptCandidate() {
  if (loading.value) return
  loading.value = true
  try {
    const result = await suggestionsStore.acceptTaskCandidate(props.candidate.id)
    if (result) {
      emit('accepted', {
        taskId: result.taskId,
        title: props.candidate.text,
        duplicateWarning: result.duplicateWarning ?? null,
        placementRecommendation: result.placementRecommendation ?? null,
      })
    }
  } catch (error: any) {
    const message = error?.message || 'Unknown error'
    emit('failed', { candidateId: props.candidate.id, title: props.candidate.text, message })
  } finally {
    loading.value = false
  }
}

async function dismissCandidate() {
  if (loading.value) return
  loading.value = true
  try {
    await suggestionsStore.dismissTaskCandidate(props.candidate.id)
  } finally {
    loading.value = false
  }
}
</script>
