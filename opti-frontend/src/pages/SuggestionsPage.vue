<template>
  <div class="py-6">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div class="md:flex md:items-center md:justify-between mb-8">
        <div class="flex-1 min-w-0">
          <h1 class="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            {{ t.suggestions.title }}
          </h1>
          <p class="mt-2 text-sm text-gray-500">
            {{ t.suggestions.subtitle }}
          </p>
        </div>
        <div class="mt-4 flex md:mt-0 md:ml-4 gap-2">
          <button
            @click="handleRefresh"
            :disabled="loading"
            class="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
          >
            <svg class="w-4 h-4 mr-2" :class="{ 'animate-spin': loading }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
            </svg>
            {{ t.suggestions.refreshButton }}
          </button>
          <button
            @click="handleGenerate"
            :disabled="loading"
            class="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
          >
            <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path>
            </svg>
            {{ t.suggestions.generateButton }}
          </button>
        </div>
      </div>

      <div class="mb-6">
        <input
          type="date"
          v-model="selectedDate"
          @change="handleDateChange"
          class="block w-full sm:w-auto px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
        />
      </div>

      <div v-if="loading" class="flex justify-center items-center py-12">
        <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        <p class="ml-4 text-gray-600">{{ t.suggestions.loading }}</p>
      </div>

      <div v-else-if="error" class="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded relative mb-6">
        {{ error }}
      </div>

      <div v-else-if="!dailyReview" class="text-center py-12">
        <div class="bg-gray-50 rounded-full p-4 mb-4 mx-auto w-16 h-16 flex items-center justify-center">
          <svg class="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
          </svg>
        </div>
        <p class="text-gray-600 mb-4">{{ t.suggestions.noReview }}</p>
        <button
          @click="handleGenerate"
          class="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
        >
          {{ t.suggestions.generateButton }}
        </button>
      </div>

      <div v-else class="space-y-6">
        <div class="bg-white rounded-lg shadow-sm border p-6">
          <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4 mb-4">
            <div>
              <h2 class="text-lg font-semibold text-gray-900">{{ t.suggestions.explanation }}</h2>
              <p class="text-sm text-gray-500 mt-1">
                {{ explanationMetaText }}
              </p>
            </div>
            <div class="flex flex-wrap gap-2">
              <span
                v-if="suggestionsLastGeneratedAtText"
                class="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-blue-50 text-blue-700"
              >
                {{ suggestionsLastGeneratedAtText }}
              </span>
              <span
                v-if="dailyReview.orchestration_run_id"
                class="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700"
              >
                Orchestration-linked
              </span>
            </div>
          </div>

          <p class="text-gray-700 mb-4">{{ dailyReview.summary_text }}</p>
          <div class="flex flex-wrap gap-2 mb-3">
            <span class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-red-100 text-red-800">
              {{ t.suggestions.bottlenecks[dailyReview.primary_bottleneck] }}
            </span>
            <span
              v-for="factor in dailyReview.contributing_factors"
              :key="factor"
              class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-yellow-100 text-yellow-800"
            >
              {{ t.suggestions.bottlenecks[factor] }}
            </span>
          </div>
          <p class="text-sm text-gray-600">
            {{ whySuggestionsExistText }}
          </p>
        </div>

        <div class="bg-white rounded-lg shadow-sm border p-6">
          <h2 class="text-lg font-semibold text-gray-900 mb-4">{{ t.suggestions.adaptationCandidates }}</h2>
          <div v-if="pendingAdaptationCandidates.length === 0" class="text-center py-8 text-gray-500">
            {{ t.suggestions.noCandidates }}
          </div>
          <div v-else class="space-y-4">
            <AdaptationCandidateCard
              v-for="candidate in pendingAdaptationCandidates"
              :key="candidate.id"
              :candidate="candidate"
              @accept="handleAcceptAdaptation"
              @dismiss="handleDismissAdaptation"
            />
          </div>
        </div>

        <div class="bg-white rounded-lg shadow-sm border p-6">
          <h2 class="text-lg font-semibold text-gray-900 mb-4">{{ t.suggestions.taskCandidates }}</h2>
          <div v-if="pendingTaskCandidates.length === 0" class="text-center py-8 text-gray-500">
            {{ t.suggestions.noCandidates }}
          </div>
          <div v-else class="space-y-6">
            <div
              v-for="group in groupedTaskSections"
              :key="group.group_id"
              class="border border-gray-200 rounded-lg p-4 bg-gray-50"
            >
              <div class="mb-4 flex items-start justify-between">
                <div class="flex-1">
                  <div class="flex items-center gap-2 mb-1">
                    <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-gray-200 text-gray-800">
                      {{ getGroupLabel(group.group_type) }}
                    </span>
                    <span class="text-sm text-gray-600">{{ group.candidates.length }}</span>
                  </div>
                  <p class="text-sm text-gray-600">{{ group.group_reason }}</p>
                </div>
                <button
                  @click="openGroupAcceptanceModal(group.group_id, group.candidates.length)"
                  :disabled="loading"
                  class="ml-4 inline-flex items-center px-3 py-1.5 border border-transparent text-xs font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
                >
                  {{ currentLanguage === 'ru' ? `Принять все ${group.candidates.length}` : `Accept all ${group.candidates.length}` }}
                </button>
              </div>

              <div class="space-y-4">
                <TaskCandidateCard
                  v-for="candidate in group.candidates"
                  :key="candidate.id"
                  :candidate="candidate"
                  :group-context="getGroupLabel(group.group_type)"
                  :error-message="suggestionsStore.taskCandidateErrors[candidate.id]"
                  @accept-intent="openAcceptanceModal"
                  @dismiss="handleDismissTask"
                />
              </div>
            </div>

            <div v-if="ungroupedPendingTaskCandidates.length > 0" class="space-y-4">
              <TaskCandidateCard
                v-for="candidate in ungroupedPendingTaskCandidates"
                :key="candidate.id"
                :candidate="candidate"
                @accept-intent="openAcceptanceModal"
                @dismiss="handleDismissTask"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <AcceptanceModal
    v-if="acceptanceCandidate || acceptanceGroupId"
    :visible="acceptanceModalVisible"
    :candidate="acceptanceCandidate"
    :group-id="acceptanceGroupId"
    :group-count="acceptanceGroupCount"
    :selected-review-date="selectedDate"
    :submitting="modalSubmitting"
    @close="closeAcceptanceModal"
    @accept="handleConfirmTaskAcceptance"
    @accept-group="handleConfirmGroupAcceptance"
  />

  <ToastNotification
    :visible="toastVisible"
    :message="toastMessage"
    :link-to="toastLinkTo"
    :link-text="toastLinkText"
    @close="closeToast"
  />
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useSuggestionsStore } from '@/stores/suggestions'
import { useLanguage } from '@/composables/useLanguage'
import { getLocalDateString } from '@/utils/date'
import AdaptationCandidateCard from '@/features/suggestions/AdaptationCandidateCard.vue'
import TaskCandidateCard from '@/features/suggestions/TaskCandidateCard.vue'
import AcceptanceModal from '@/features/suggestions/AcceptanceModal.vue'
import ToastNotification from '@/components/common/ToastNotification.vue'
import type {
  TaskCandidate,
  TaskCandidateGroup,
  AttachmentOpportunity,
  MaterializationOption,
  DayContextWarning,
} from '@/types/suggestion'

const suggestionsStore = useSuggestionsStore()
const { t, currentLanguage } = useLanguage()
const route = useRoute()
const router = useRouter()

function resolveRouteDate(value: unknown): string {
  return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value)
    ? value
    : getLocalDateString()
}

const selectedDate = ref<string>(resolveRouteDate(route.query.date))

const toastVisible = ref(false)
const toastMessage = ref('')
const toastLinkTo = ref<string | null>(null)
const toastLinkText = ref<string | null>(null)

const acceptanceModalVisible = ref(false)
const acceptanceCandidateId = ref<string | null>(null)
const acceptanceGroupId = ref<string | null>(null)
const acceptanceGroupCount = ref(0)
const modalSubmitting = ref(false)

let toastTimeout: ReturnType<typeof setTimeout> | null = null

function showToast(message: string, linkTo?: string, linkText?: string) {
  if (toastTimeout) {
    clearTimeout(toastTimeout)
  }
  toastMessage.value = message
  toastLinkTo.value = linkTo || null
  toastLinkText.value = linkText || null
  toastVisible.value = true

  toastTimeout = setTimeout(() => {
    toastVisible.value = false
  }, 6500)
}

function closeToast() {
  if (toastTimeout) {
    clearTimeout(toastTimeout)
  }
  toastVisible.value = false
}

const dailyReview = computed(() => suggestionsStore.dailyReview)
const pendingAdaptationCandidates = computed(() => suggestionsStore.pendingAdaptationCandidates)
const pendingTaskCandidates = computed(() => suggestionsStore.pendingTaskCandidates)
const taskCandidateGroups = computed(() => suggestionsStore.taskCandidateGroups)
const loading = computed(() => suggestionsStore.loading)
const error = computed(() => suggestionsStore.error)

const acceptanceCandidate = computed<TaskCandidate | null>(() => {
  if (!acceptanceCandidateId.value) return null
  return pendingTaskCandidates.value.find((candidate) => candidate.id === acceptanceCandidateId.value) ?? null
})

const groupedTaskSections = computed(() => {
  const pendingById = new Map(pendingTaskCandidates.value.map((candidate) => [candidate.id, candidate]))

  return taskCandidateGroups.value
    .map((group) => {
      const candidates = group.candidate_ids
        .map((id) => pendingById.get(id))
        .filter((candidate): candidate is TaskCandidate => Boolean(candidate))

      return {
        ...group,
        candidates,
      }
    })
    .filter((group) => group.candidates.length > 0)
})

const groupedCandidateIds = computed(() => {
  return new Set(groupedTaskSections.value.flatMap((group) => group.candidates.map((candidate) => candidate.id)))
})

const ungroupedPendingTaskCandidates = computed(() => {
  return pendingTaskCandidates.value.filter((candidate) => !groupedCandidateIds.value.has(candidate.id))
})

const suggestionsLastGeneratedAtText = computed(() => {
  if (!dailyReview.value?.last_suggestions_generated_at) return null

  const generated = new Date(dailyReview.value.last_suggestions_generated_at)
  const now = new Date()
  const diffMs = now.getTime() - generated.getTime()
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
  const diffMinutes = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60))

  if (currentLanguage.value === 'ru') {
    if (diffHours < 1) {
      return diffMinutes < 5 ? 'Только что сгенерировано' : `Сгенерировано ${diffMinutes} мин назад`
    }
    if (diffHours < 24) {
      return `Сгенерировано ${diffHours} ч назад`
    }
    return `Сгенерировано ${generated.toLocaleDateString('ru-RU')}`
  }

  if (diffHours < 1) {
    return diffMinutes < 5 ? 'Just generated' : `Generated ${diffMinutes} min ago`
  }
  if (diffHours < 24) {
    return `Generated ${diffHours}h ago`
  }
  return `Generated ${generated.toLocaleDateString('en-US')}`
})

const explanationMetaText = computed(() => {
  if (currentLanguage.value === 'ru') {
    return 'Анализ выполнения и выявленные узкие места'
  }
  return 'Execution analysis and identified bottlenecks'
})

const whySuggestionsExistText = computed(() => {
  if (!dailyReview.value) return ''

  const bottleneck = t.value.suggestions.bottlenecks[dailyReview.value.primary_bottleneck]

  if (currentLanguage.value === 'ru') {
    return `Эти рекомендации основаны на выявленном узком месте: ${bottleneck}`
  }
  return `These suggestions are based on the identified bottleneck: ${bottleneck}`
})

function getGroupLabel(groupType: TaskCandidateGroup['group_type']) {
  const labels: Record<TaskCandidateGroup['group_type'], string> = {
    errand_batch: t.value.suggestions.grouping.batchOpportunity,
    related_work: t.value.suggestions.grouping.relatedWork,
    event_attached: t.value.suggestions.grouping.aroundEvent,
  }

  return labels[groupType]
}

function openAcceptanceModal(candidateId: string) {
  acceptanceCandidateId.value = candidateId
  acceptanceGroupId.value = null
  acceptanceGroupCount.value = 0
  acceptanceModalVisible.value = true
  modalSubmitting.value = false
}

function openGroupAcceptanceModal(groupId: string, count: number) {
  acceptanceCandidateId.value = null
  acceptanceGroupId.value = groupId
  acceptanceGroupCount.value = count
  acceptanceModalVisible.value = true
  modalSubmitting.value = false
}

function closeAcceptanceModal() {
  if (modalSubmitting.value) return
  acceptanceModalVisible.value = false
  acceptanceCandidateId.value = null
  acceptanceGroupId.value = null
  acceptanceGroupCount.value = 0
  modalSubmitting.value = false
}

async function handleRefresh() {
  await suggestionsStore.fetchDailyReview(selectedDate.value)
}

async function handleGenerate() {
  await suggestionsStore.generateDailyReview(selectedDate.value, currentLanguage.value)
}

async function handleDateChange() {
  await router.replace({
    query: {
      ...route.query,
      date: selectedDate.value,
    },
  })
}

async function handleAcceptAdaptation(id: string) {
  await suggestionsStore.acceptAdaptationCandidate(id)
}

async function handleDismissAdaptation(id: string) {
  await suggestionsStore.dismissAdaptationCandidate(id)
}

function buildAcceptToastMessage(payload: {
  title: string
  taskId: string
  materializationOption?: MaterializationOption
  recommendedOption?: MaterializationOption | null
  duplicateWarning?: { detected: boolean; similar_tasks: { id: string; title: string }[] } | null
  attachmentOpportunities?: AttachmentOpportunity[]
  attachToTaskId?: string
  dayContextWarning?: DayContextWarning | null
}) {
  const parts: string[] = [
    t.value.common.taskCreated.replace('{title}', payload.title)
  ]

  if (payload.duplicateWarning?.detected && payload.duplicateWarning.similar_tasks.length > 0) {
    parts.push(
      t.value.suggestions.postAccept.duplicateWarning.replace(
        '{title}',
        payload.duplicateWarning.similar_tasks[0].title
      )
    )
  }

  if (payload.materializationOption === 'attach_to_task' && payload.attachToTaskId) {
    const attachedTo = payload.attachmentOpportunities?.find(
      (opportunity) => opportunity.target_task_id === payload.attachToTaskId
    )

    if (attachedTo?.target_task_title) {
      parts.push(
        t.value.suggestions.postAccept.groupedWithTask.replace('{title}', attachedTo.target_task_title)
      )
    } else {
      parts.push(t.value.suggestions.postAccept.attachedWithSharedBatch)
    }
  }

  if (payload.recommendedOption && payload.materializationOption && payload.recommendedOption !== payload.materializationOption) {
    parts.push(
      t.value.suggestions.postAccept.recommendationDiffered.replace(
        '{option}',
        t.value.suggestions.materializationOptions[payload.recommendedOption]
      )
    )
  }

  if (payload.dayContextWarning?.detected) {
    parts.push(
      t.value.suggestions.postAccept.dayContextWarning.replace('{reason}', payload.dayContextWarning.reason)
    )
  }

  return parts.join(' • ')
}

async function handleConfirmTaskAcceptance(payload: {
  materializationOption: MaterializationOption
  attachToTaskId?: string
}) {
  if (!acceptanceCandidate.value || modalSubmitting.value) return

  const currentCandidate = acceptanceCandidate.value
  modalSubmitting.value = true

  try {
    const result = await suggestionsStore.acceptTaskCandidate(currentCandidate.id, {
      materializationOption: payload.materializationOption,
      attachToTaskId: payload.attachToTaskId,
    })

    if (!result) return

    const toast = buildAcceptToastMessage({
      title: currentCandidate.text,
      taskId: result.taskId,
      materializationOption: result.materializationOption,
      recommendedOption: result.recommendedOption,
      duplicateWarning: result.duplicateWarning,
      attachmentOpportunities: result.attachmentOpportunities,
      attachToTaskId: payload.attachToTaskId,
      dayContextWarning: result.dayContextWarning,
    })

    showToast(toast, `/tasks?task=${result.taskId}`, t.value.common.view)
    acceptanceModalVisible.value = false
    acceptanceCandidateId.value = null
    acceptanceGroupId.value = null
    acceptanceGroupCount.value = 0
  } catch (error: any) {
    showToast(t.value.suggestions.taskAcceptFailed.replace('{title}', currentCandidate.text))
  } finally {
    modalSubmitting.value = false
  }
}

async function handleConfirmGroupAcceptance(payload: {
  materializationOption: MaterializationOption
  attachToTaskId?: string
}) {
  if (!acceptanceGroupId.value || modalSubmitting.value) return

  const currentGroupId = acceptanceGroupId.value
  modalSubmitting.value = true

  try {
    const result = await suggestionsStore.acceptTaskCandidateGroup(currentGroupId, {
      materializationOption: payload.materializationOption,
      attachToTaskId: payload.attachToTaskId,
    })

    if (!result) return

    const successMessage = currentLanguage.value === 'ru'
      ? `Создано задач: ${result.accepted_count}`
      : `Created ${result.accepted_count} tasks`

    const failureMessage = result.failed_count > 0
      ? (currentLanguage.value === 'ru'
          ? ` • Не удалось: ${result.failed_count}`
          : ` • Failed: ${result.failed_count}`)
      : ''

    showToast(`${successMessage}${failureMessage}`)
    acceptanceModalVisible.value = false
    acceptanceCandidateId.value = null
    acceptanceGroupId.value = null
    acceptanceGroupCount.value = 0
  } catch (error: any) {
    const errorMessage = currentLanguage.value === 'ru'
      ? `Не удалось принять группу: ${error.message || 'Попробуйте снова'}`
      : `Failed to accept group: ${error.message || 'Please try again'}`
    showToast(errorMessage)
  } finally {
    modalSubmitting.value = false
  }
}

async function handleDismissTask(id: string) {
  await suggestionsStore.dismissTaskCandidate(id)
}

watch(
  () => route.query.date,
  async (newDate) => {
    const resolved = resolveRouteDate(newDate)
    if (selectedDate.value !== resolved) {
      selectedDate.value = resolved
    }

    try {
      await suggestionsStore.fetchDailyReview(resolved)
    } catch (e) {
      console.log('No existing review for selected date')
    }
  },
  { immediate: true }
)

onMounted(async () => {
  if (route.query.date === undefined) {
    await router.replace({
      query: {
        ...route.query,
        date: selectedDate.value,
      },
    })
  }
})
</script>
