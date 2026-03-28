<template>
  <div class="task-card bg-white rounded-lg shadow-sm border border-gray-200 p-4">
    <div class="flex justify-between items-start mb-2 gap-4">
      <div class="min-w-0 flex-1">
        <div class="flex items-start gap-2">
          <h3 class="text-lg font-semibold text-gray-900 flex-1">{{ candidate.text }}</h3>
          <span
            v-if="groupContextBadge"
            class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-purple-100 text-purple-800 shrink-0"
          >
            {{ groupContextBadge }}
          </span>
        </div>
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
        
        <!-- Inline attachment summary -->
        <div
          v-if="attachmentSummary"
          class="mt-2 text-sm text-blue-700 bg-blue-50 rounded px-2 py-1"
        >
          {{ attachmentSummary }}
        </div>

        <div
          v-if="errorMessage"
          class="mt-2 text-sm text-red-700 bg-red-50 border border-red-200 rounded px-2 py-1"
        >
          {{ errorMessage }}
        </div>
      </div>
      <div class="flex gap-2 shrink-0">
        <button
          v-if="candidate.status === 'pending'"
          @click="emitAcceptIntent"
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
  groupContext?: string | null
  errorMessage?: string | null
}

const props = defineProps<Props>()
const emit = defineEmits<{
  acceptIntent: [candidateId: string]
  dismiss: [candidateId: string]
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

const groupContextBadge = computed(() => props.groupContext ?? null)

const attachmentSummary = computed(() => {
  const opportunities = props.candidate.attachment_opportunities
  if (!opportunities || opportunities.length === 0) return null

  const topOpportunity = opportunities.reduce((top, current) =>
    current.confidence > top.confidence ? current : top
  )

  const typeLabels: Record<string, string> = {
    errand_batch: t.value.suggestions.attachmentTypes.errandBatch,
    related_work: t.value.suggestions.attachmentTypes.relatedWork,
    event_attached: t.value.suggestions.attachmentTypes.eventAttached
  }

  const typeLabel = typeLabels[topOpportunity.attachment_type] || topOpportunity.attachment_type

  if (topOpportunity.target_task_title) {
    return t.value.suggestions.attachmentSummary.withTask
      .replace('{type}', typeLabel)
      .replace('{title}', topOpportunity.target_task_title)
  }

  return t.value.suggestions.attachmentSummary.contextOnly.replace('{type}', typeLabel)
})

function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  })
}

function emitAcceptIntent() {
  emit('acceptIntent', props.candidate.id)
}

async function dismissCandidate() {
  if (loading.value) return
  loading.value = true
  try {
    await suggestionsStore.dismissTaskCandidate(props.candidate.id)
    emit('dismiss', props.candidate.id)
  } finally {
    loading.value = false
  }
}
</script>
