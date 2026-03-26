<template>
  <div class="adaptation-card bg-white rounded-lg shadow-sm border border-gray-200 p-4">
    <div class="flex justify-between items-start mb-2 gap-4">
      <div class="min-w-0 flex-1">
        <h3 class="text-lg font-semibold text-gray-900">{{ candidate.proposed_change }}</h3>
        <div class="flex items-center gap-2 mt-1 flex-wrap">
          <span
            class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium"
            :class="kindBadgeClass"
          >
            {{ candidateKindLabel }}
          </span>
          <span
            class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium"
            :class="statusBadgeClass"
          >
            {{ statusLabel }}
          </span>
          <router-link
            v-if="canViewAppliedSlot"
            :to="`/calendar?slot=${candidate.applied_entity_id}`"
            class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800 hover:bg-blue-200 transition-colors"
          >
            {{ t.suggestions.viewCalendarSlot }}
          </router-link>
        </div>
        <p class="text-gray-600 text-sm mt-2">
          {{ candidate.reason_summary }}
        </p>
      </div>
      <div class="flex gap-2 shrink-0 items-start">
        <div v-if="candidate.status === 'pending' && !candidate.can_accept" class="text-right">
          <div
            class="inline-flex items-center px-2 py-1 rounded-md text-xs font-medium bg-gray-100 text-gray-700"
            :title="acceptanceHint"
          >
            {{ t.suggestions.cannotAccept }}
          </div>
          <div
            v-if="candidate.acceptance?.reason_text"
            class="text-xs text-gray-500 mt-1 text-right"
          >
            {{ candidate.acceptance.reason_text[currentLanguage] || candidate.acceptance.reason_text.en }}
          </div>
        </div>
        <button
          v-if="candidate.status === 'pending' && candidate.can_accept"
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
      <span v-if="candidate.target_ref">{{ candidate.target_ref }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useSuggestionsStore } from '@/stores/suggestions'
import { useLanguage } from '@/composables/useLanguage'
import type { AdaptationCandidate, CandidateKind, SuggestionStatus } from '@/types/suggestion'

interface Props {
  candidate: AdaptationCandidate
}

const props = defineProps<Props>()
const router = useRouter()
const suggestionsStore = useSuggestionsStore()
const { t, currentLanguage } = useLanguage()
const loading = ref(false)

const kindBadgeClass = computed(() => {
  const classes: Record<CandidateKind, string> = {
    reduce_scope: 'bg-blue-100 text-blue-800',
    schedule_buffer: 'bg-purple-100 text-purple-800',
    increase_energy: 'bg-green-100 text-green-800',
    delegate_task: 'bg-yellow-100 text-yellow-800',
    create_min_viable_version: 'bg-indigo-100 text-indigo-800',
    task_to_calendar: 'bg-cyan-100 text-cyan-800'
  }
  return classes[props.candidate.candidate_kind]
})

const statusBadgeClass = computed(() => {
  const classes: Record<SuggestionStatus, string> = {
    pending: 'bg-gray-100 text-gray-800',
    accepted: 'bg-green-100 text-green-800',
    dismissed: 'bg-red-100 text-red-800'
  }
  return classes[props.candidate.status]
})

const candidateKindLabel = computed(() => t.value.suggestions.candidateKinds[props.candidate.candidate_kind])

const statusLabel = computed(() => {
  const labels: Record<SuggestionStatus, string> = {
    pending: t.value.suggestions.pending,
    accepted: t.value.suggestions.accepted,
    dismissed: t.value.suggestions.dismissed
  }
  return labels[props.candidate.status]
})

const canViewAppliedSlot = computed(() =>
  props.candidate.applied_entity_type === 'calendar_slot' && !!props.candidate.applied_entity_id
)

const acceptanceHint = computed(() =>
  props.candidate.acceptance?.reason_text?.[currentLanguage.value]
  ?? t.value.suggestions.cannotAcceptHint
)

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
    const result = await suggestionsStore.acceptAdaptationCandidate(props.candidate.id)
    if (result?.appliedEntityType === 'calendar_slot') {
      router.push(`/calendar?slot=${result.appliedEntityId}`)
    }
  } finally {
    loading.value = false
  }
}

async function dismissCandidate() {
  if (loading.value) return
  loading.value = true
  try {
    await suggestionsStore.dismissAdaptationCandidate(props.candidate.id)
  } finally {
    loading.value = false
  }
}
</script>
