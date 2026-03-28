<template>
  <div
    v-if="visible"
    class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4"
    @click.self="handleClose"
  >
    <div class="bg-white rounded-lg shadow-xl max-w-lg w-full max-h-[90vh] overflow-y-auto">
      <!-- Header -->
      <div class="px-6 py-4 border-b border-gray-200">
        <h2 class="text-xl font-semibold text-gray-900">
          {{ modalTitle }}
        </h2>
        <p v-if="!isGroupMode && candidate" class="text-sm text-gray-600 mt-1">
          {{ candidate.text }}
        </p>
        <p v-else class="text-sm text-gray-600 mt-1">
          {{ groupExplainerText }}
        </p>
      </div>

      <!-- Body -->
      <div class="px-6 py-4 space-y-4">
        <!-- Attachment summary (if available) -->
        <div
          v-if="topAttachmentOpportunity"
          class="bg-blue-50 border border-blue-200 rounded-md p-3"
        >
          <p class="text-sm text-blue-900">
            {{ formatAttachmentSummary(topAttachmentOpportunity) }}
          </p>
        </div>

        <div
          v-if="isGroupMode"
          class="bg-amber-50 border border-amber-200 rounded-md p-3"
        >
          <p class="text-sm text-amber-900">
            {{ t.suggestions.acceptanceModal.groupPartialFailureWarning }}
          </p>
        </div>

        <!-- Materialization options -->
        <div class="space-y-3">
          <label class="block">
            <input
              type="radio"
              v-model="selectedOption"
              value="create_today"
              class="mr-2"
            />
            <span class="font-medium">{{ t.suggestions.acceptanceModal.createToday }}</span>
            <p class="text-sm text-gray-600 ml-6 mt-1">
              {{ t.suggestions.acceptanceModal.createTodayHelp }}
            </p>
          </label>

          <label v-if="showCreateTomorrow" class="block">
            <input
              type="radio"
              v-model="selectedOption"
              value="create_tomorrow"
              class="mr-2"
            />
            <span class="font-medium">{{ t.suggestions.acceptanceModal.createTomorrow }}</span>
            <p class="text-sm text-gray-600 ml-6 mt-1">
              {{ t.suggestions.acceptanceModal.createTomorrowHelp }}
            </p>
          </label>

          <div v-if="attachmentOptions.length > 0" class="space-y-2">
            <label
              v-for="option in attachmentOptions"
              :key="option.target_task_id || option.target_task_title || option.attachment_type"
              class="block"
            >
              <input
                type="radio"
                v-model="selectedOption"
                :value="`attach_to_task:${option.target_task_id}`"
                class="mr-2"
              />
              <span class="font-medium">
                {{ t.suggestions.acceptanceModal.groupWithTask.replace('{title}', option.target_task_title || 'task') }}
              </span>
              <p class="text-sm text-gray-600 ml-6 mt-1">
                {{ t.suggestions.acceptanceModal.groupWithTaskHelp }}
              </p>
            </label>
          </div>
        </div>
      </div>

      <!-- Footer -->
      <div class="px-6 py-4 border-t border-gray-200 flex justify-end gap-3">
        <button
          @click="handleClose"
          :disabled="isSubmitting"
          class="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
        >
          {{ t.common.cancel }}
        </button>
        <button
          @click="handleAccept"
          :disabled="isSubmitting"
          class="px-4 py-2 border border-transparent rounded-md text-sm font-medium text-white bg-green-600 hover:bg-green-700 disabled:opacity-50"
        >
          {{ isSubmitting ? t.common.processing : t.suggestions.accept }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useLanguage } from '@/composables/useLanguage'
import { getLocalDateString } from '@/utils/date'
import type { TaskCandidate, AttachmentOpportunity, MaterializationOption } from '@/types/suggestion'

interface AcceptancePayload {
  materializationOption: MaterializationOption
  attachToTaskId?: string
}

interface Props {
  visible: boolean
  candidate?: TaskCandidate | null
  groupId?: string | null
  groupCount?: number
  selectedReviewDate: string
  submitting?: boolean
}

const props = defineProps<Props>()
const emit = defineEmits<{
  close: []
  accept: [payload: AcceptancePayload]
  acceptGroup: [payload: AcceptancePayload]
}>()

const { t } = useLanguage()
const selectedOption = ref<string>('create_today')
const isSubmitting = computed(() => props.submitting === true)

watch(
  () => [props.visible, props.candidate?.id, props.groupId] as const,
  () => {
    selectedOption.value = 'create_today'
  }
)

const isGroupMode = computed(() => Boolean(props.groupId))

const modalTitle = computed(() => {
  if (isGroupMode.value) {
    return t.value.suggestions.acceptanceModal.groupTitle.replace(
      '{count}',
      String(props.groupCount ?? 0)
    )
  }
  return t.value.suggestions.acceptanceModal.title
})

const groupExplainerText = computed(() => {
  return t.value.suggestions.acceptanceModal.groupExplainer
    .replace('{count}', String(props.groupCount ?? 0))
    .replace('{tag}', `batch-${props.selectedReviewDate}`)
})

const topAttachmentOpportunity = computed<AttachmentOpportunity | null>(() => {
  if (isGroupMode.value || !props.candidate?.attachment_opportunities || props.candidate.attachment_opportunities.length === 0) {
    return null
  }
  return props.candidate.attachment_opportunities.reduce((top, current) =>
    current.confidence > top.confidence ? current : top
  )
})

const attachmentOptions = computed<AttachmentOpportunity[]>(() => {
  if (isGroupMode.value || !props.candidate?.attachment_opportunities) return []
  return props.candidate.attachment_opportunities.filter(
    (opp) => opp.target_task_id && opp.target_task_title
  )
})

const showCreateTomorrow = computed(() => {
  const today = getLocalDateString()
  return props.selectedReviewDate === today
})

function formatAttachmentSummary(opportunity: AttachmentOpportunity): string {
  const typeLabels: Record<string, string> = {
    errand_batch: t.value.suggestions.attachmentTypes.errandBatch,
    related_work: t.value.suggestions.attachmentTypes.relatedWork,
    event_attached: t.value.suggestions.attachmentTypes.eventAttached
  }
  const typeLabel = typeLabels[opportunity.attachment_type] || opportunity.attachment_type
  
  if (opportunity.target_task_title) {
    return t.value.suggestions.acceptanceModal.attachmentSummaryWithTask
      .replace('{type}', typeLabel)
      .replace('{title}', opportunity.target_task_title)
  }
  
  return t.value.suggestions.acceptanceModal.attachmentSummaryNoTask.replace('{type}', typeLabel)
}

function handleClose() {
  if (isSubmitting.value) return
  emit('close')
}

function handleAccept() {
  if (isSubmitting.value) return

  const option = selectedOption.value
  const payload: AcceptancePayload = option.startsWith('attach_to_task:')
    ? {
        materializationOption: 'attach_to_task',
        attachToTaskId: option.split(':')[1]
      }
    : {
        materializationOption: option as MaterializationOption
      }

  if (isGroupMode.value) {
    emit('acceptGroup', payload)
  } else {
    emit('accept', payload)
  }
}
</script>
