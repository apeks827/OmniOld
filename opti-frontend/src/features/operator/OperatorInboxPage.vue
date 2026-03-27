<template>
  <div class="px-4 py-6 pb-20 sm:px-6 md:pb-6">
    <div class="mx-auto max-w-6xl space-y-6">
      <header class="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <h1 class="text-2xl font-semibold text-gray-900">{{ t.operator.title }}</h1>
          <p class="mt-1 max-w-2xl text-sm text-gray-600">{{ t.operator.subtitle }}</p>
        </div>

        <button
          type="button"
          class="inline-flex items-center justify-center self-start rounded-xl border border-gray-300 bg-white px-4 py-2.5 text-sm font-medium text-gray-700 shadow-sm transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60"
          :disabled="refreshing"
          @click="refreshAll"
        >
          <svg class="mr-2 h-4 w-4" :class="{ 'animate-spin': refreshing }" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h5M20 20v-5h-5M5.64 18.36A9 9 0 104.22 7.5" />
          </svg>
          {{ t.operator.refresh }}
        </button>
      </header>

      <OperatorCaptureBar @captured="handleCapture" />

      <section class="rounded-2xl border border-gray-200 bg-white px-4 py-4 shadow-sm sm:px-5">
        <div class="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p class="text-xs font-medium uppercase tracking-wide text-gray-500">{{ t.operator.todayLabel }}</p>
            <p class="mt-1 text-sm text-gray-700">{{ todayDateLabel }}</p>
          </div>

          <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div class="rounded-xl bg-gray-50 px-3 py-2">
              <div class="text-xs text-gray-500">{{ t.operator.summaryTasks }}</div>
              <div class="mt-1 text-lg font-semibold text-gray-900">{{ today.tasks.length }}</div>
            </div>
            <div class="rounded-xl bg-gray-50 px-3 py-2">
              <div class="text-xs text-gray-500">{{ t.operator.summarySuggestions }}</div>
              <div class="mt-1 text-lg font-semibold text-gray-900">{{ today.suggestions.length }}</div>
            </div>
            <div class="rounded-xl bg-gray-50 px-3 py-2">
              <div class="text-xs text-gray-500">{{ t.operator.summaryCalendar }}</div>
              <div class="mt-1 text-lg font-semibold text-gray-900">{{ today.calendar.length }}</div>
            </div>
            <div class="rounded-xl bg-gray-50 px-3 py-2">
              <div class="text-xs text-gray-500">{{ t.operator.summaryInbox }}</div>
              <div class="mt-1 text-lg font-semibold text-gray-900">{{ today.inbox_count }}</div>
            </div>
          </div>
        </div>
      </section>

      <p v-if="feedbackMessage" class="text-sm" :class="feedbackToneClass">
        {{ feedbackMessage }}
      </p>

      <div v-if="initialLoading" class="rounded-2xl border border-gray-200 bg-white px-6 py-14 text-center shadow-sm">
        <div class="mx-auto h-8 w-8 animate-spin rounded-full border-2 border-blue-200 border-t-blue-600"></div>
        <p class="mt-4 text-sm text-gray-600">{{ t.operator.loading }}</p>
      </div>

      <div v-else-if="loadError" class="rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-sm text-red-700 shadow-sm">
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <span>{{ loadError }}</span>
          <button
            type="button"
            class="inline-flex items-center justify-center rounded-lg bg-white px-3 py-2 font-medium text-red-700 shadow-sm transition hover:bg-red-100"
            @click="refreshAll"
          >
            {{ t.common.tryAgain }}
          </button>
        </div>
      </div>

      <div v-else class="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,0.95fr)_minmax(320px,0.75fr)]">
        <section class="space-y-6">
          <div class="rounded-2xl border border-gray-200 bg-white shadow-sm">
            <div class="flex items-center justify-between border-b border-gray-100 px-5 py-4">
              <div>
                <h2 class="text-base font-semibold text-gray-900">{{ t.operator.inboxSectionTitle }}</h2>
                <p class="mt-1 text-sm text-gray-500">{{ t.operator.inboxSectionSubtitle }}</p>
              </div>
              <span class="rounded-full bg-gray-100 px-2.5 py-1 text-xs font-medium text-gray-600">
                {{ inbox.total }}
              </span>
            </div>

            <div v-if="inbox.items.length === 0" class="px-6 py-12">
              <div class="mx-auto max-w-sm text-center">
                <div class="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-gray-100">
                  <svg class="h-6 w-6 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 8h14M5 12h10M5 16h8" />
                  </svg>
                </div>
                <h3 class="mt-4 text-base font-medium text-gray-900">{{ t.operator.emptyTitle }}</h3>
                <p class="mt-2 text-sm text-gray-500">{{ t.operator.emptyDescription }}</p>
              </div>
            </div>

            <ul v-else class="divide-y divide-gray-100">
              <li v-for="item in inbox.items" :key="item.id" class="px-5 py-4">
                <div class="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div class="min-w-0 flex-1">
                    <p class="text-sm leading-6 text-gray-900">{{ item.text }}</p>
                    <div class="mt-2 flex flex-wrap items-center gap-2 text-xs text-gray-500">
                      <span class="rounded-full bg-gray-100 px-2.5 py-1 font-medium text-gray-600">{{ sourceLabel(item.source) }}</span>
                      <span>{{ relativeTime(item.created_at) }}</span>
                    </div>
                  </div>

                  <button
                    type="button"
                    class="inline-flex items-center justify-center rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
                    :disabled="busyTargetId === item.id"
                    @click="discardInboxItem(item.id)"
                  >
                    {{ busyTargetId === item.id ? t.operator.working : t.operator.discard }}
                  </button>
                </div>
              </li>
            </ul>
          </div>
        </section>

        <aside class="space-y-4">
          <section class="rounded-2xl border border-gray-200 bg-white shadow-sm">
            <div class="border-b border-gray-100 px-5 py-4">
              <h2 class="text-base font-semibold text-gray-900">{{ t.operator.todayTasksTitle }}</h2>
              <p class="mt-1 text-sm text-gray-500">{{ t.operator.todayTasksSubtitle }}</p>
            </div>
            <div v-if="today.tasks.length === 0" class="px-5 py-6 text-sm text-gray-500">
              {{ t.operator.todayTasksEmpty }}
            </div>
            <ul v-else class="divide-y divide-gray-100">
              <li v-for="task in today.tasks" :key="task.id" class="px-5 py-4">
                <div class="flex items-start justify-between gap-3">
                  <div class="min-w-0">
                    <p class="text-sm font-medium text-gray-900">{{ task.title }}</p>
                    <div class="mt-2 flex flex-wrap items-center gap-2 text-xs text-gray-500">
                      <span class="rounded-full px-2.5 py-1 font-medium" :class="priorityClass(task.priority)">
                        {{ priorityLabel(task.priority) }}
                      </span>
                      <span v-if="task.due_date">{{ dueDateLabel(task.due_date) }}</span>
                    </div>
                  </div>
                  <button
                    type="button"
                    class="inline-flex items-center justify-center rounded-lg bg-green-600 px-3 py-2 text-sm font-medium text-white transition hover:bg-green-700 disabled:cursor-not-allowed disabled:bg-green-300"
                    :disabled="busyTargetId === task.id"
                    @click="completeTask(task.id)"
                  >
                    {{ busyTargetId === task.id ? t.operator.working : t.operator.complete }}
                  </button>
                </div>
              </li>
            </ul>
          </section>

          <section class="rounded-2xl border border-gray-200 bg-white shadow-sm">
            <div class="border-b border-gray-100 px-5 py-4">
              <h2 class="text-base font-semibold text-gray-900">{{ t.operator.suggestionsTitle }}</h2>
              <p class="mt-1 text-sm text-gray-500">{{ t.operator.suggestionsSubtitle }}</p>
            </div>
            <div v-if="today.suggestions.length === 0" class="px-5 py-6 text-sm text-gray-500">
              {{ t.operator.suggestionsEmpty }}
            </div>
            <ul v-else class="divide-y divide-gray-100">
              <li v-for="suggestion in today.suggestions" :key="suggestion.id" class="px-5 py-4">
                <p class="text-sm leading-6 text-gray-900">{{ suggestion.text }}</p>
                <div class="mt-2 flex items-center gap-2 text-xs text-gray-500">
                  <span class="rounded-full bg-gray-100 px-2.5 py-1 font-medium text-gray-600">{{ suggestionKindLabel(suggestion.kind) }}</span>
                </div>
                <div class="mt-3 flex gap-2">
                  <button
                    type="button"
                    class="inline-flex items-center justify-center rounded-lg bg-blue-600 px-3 py-2 text-sm font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-blue-300"
                    :disabled="busyTargetId === suggestion.id"
                    @click="acceptSuggestion(suggestion.id, suggestion.kind)"
                  >
                    {{ busyTargetId === suggestion.id ? t.operator.working : t.suggestions.accept }}
                  </button>
                  <button
                    type="button"
                    class="inline-flex items-center justify-center rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
                    :disabled="busyTargetId === suggestion.id"
                    @click="dismissSuggestion(suggestion.id, suggestion.kind)"
                  >
                    {{ busyTargetId === suggestion.id ? t.operator.working : t.suggestions.dismiss }}
                  </button>
                </div>
              </li>
            </ul>
          </section>

          <section class="rounded-2xl border border-gray-200 bg-white shadow-sm">
            <div class="border-b border-gray-100 px-5 py-4">
              <h2 class="text-base font-semibold text-gray-900">{{ t.operator.calendarTitle }}</h2>
              <p class="mt-1 text-sm text-gray-500">{{ t.operator.calendarSubtitle }}</p>
            </div>
            <div v-if="today.calendar.length === 0" class="px-5 py-6 text-sm text-gray-500">
              {{ t.operator.calendarEmpty }}
            </div>
            <ul v-else class="divide-y divide-gray-100">
              <li v-for="entry in today.calendar" :key="entry.id" class="px-5 py-4">
                <div class="flex items-start justify-between gap-3">
                  <div>
                    <p class="text-sm font-medium text-gray-900">{{ entry.title }}</p>
                    <p class="mt-1 text-xs text-gray-500">{{ calendarTimeLabel(entry.start_time, entry.end_time, entry.all_day) }}</p>
                  </div>
                  <span class="rounded-full bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-700">
                    {{ calendarSourceLabel(entry.source) }}
                  </span>
                </div>
              </li>
            </ul>
          </section>
        </aside>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import type { OperatorInboxItem, OperatorSuggestionKind, OperatorTodayResponse } from '@/api/operator'
import { operatorApi } from '@/api/operator'
import { useLanguage } from '@/composables/useLanguage'
import OperatorCaptureBar from '@/features/operator/OperatorCaptureBar.vue'

interface InboxState {
  items: OperatorInboxItem[]
  total: number
}

const { t, currentLanguage } = useLanguage()

const today = ref<OperatorTodayResponse>({
  date: new Date().toISOString().split('T')[0],
  tasks: [],
  calendar: [],
  suggestions: [],
  inbox_count: 0
})

const inbox = ref<InboxState>({ items: [], total: 0 })
const initialLoading = ref(true)
const refreshing = ref(false)
const loadError = ref('')
const feedbackMessage = ref('')
const feedbackTone = ref<'neutral' | 'success' | 'error'>('neutral')
const busyTargetId = ref<string | null>(null)

const feedbackToneClass = computed(() => {
  const classes = {
    neutral: 'text-gray-500',
    success: 'text-green-700',
    error: 'text-red-700'
  }
  return classes[feedbackTone.value]
})

const todayDateLabel = computed(() => {
  const locale = currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US'
  return new Date(today.value.date).toLocaleDateString(locale, {
    weekday: 'long',
    month: 'long',
    day: 'numeric'
  })
})

function setFeedback(message: string, tone: 'neutral' | 'success' | 'error' = 'neutral') {
  feedbackMessage.value = message
  feedbackTone.value = tone
}

async function loadOperatorData() {
  const [todayResult, inboxResult] = await Promise.all([
    operatorApi.getToday(),
    operatorApi.getInbox(50, 0)
  ])

  if (todayResult.error || inboxResult.error) {
    loadError.value = todayResult.error?.message || inboxResult.error?.message || t.value.common.errorOccurred
    return false
  }

  if (todayResult.data) {
    today.value = todayResult.data
  }

  if (inboxResult.data) {
    inbox.value = {
      items: inboxResult.data.items,
      total: inboxResult.data.total
    }
  }

  loadError.value = ''
  return true
}

async function refreshAll() {
  refreshing.value = true
  const ok = await loadOperatorData()
  if (ok) {
    setFeedback(t.value.operator.refreshDone, 'neutral')
  }
  refreshing.value = false
  initialLoading.value = false
}

function handleCapture() {
  setFeedback(t.value.operator.captureSaved, 'success')
  void refreshAll()
}

async function completeTask(taskId: string) {
  busyTargetId.value = taskId
  const { data, error } = await operatorApi.act({
    action: 'task.complete',
    target_type: 'task',
    target_id: taskId
  })
  busyTargetId.value = null

  if (error) {
    setFeedback(error.message, 'error')
    return
  }

  setFeedback(
    data?.result.status === 'noop' ? t.value.operator.noopTaskComplete : t.value.operator.taskCompleted,
    'neutral'
  )
  await refreshAll()
}

async function discardInboxItem(itemId: string) {
  busyTargetId.value = itemId
  const { data, error } = await operatorApi.act({
    action: 'inbox.discard',
    target_type: 'inbox_item',
    target_id: itemId
  })
  busyTargetId.value = null

  if (error) {
    setFeedback(error.message, 'error')
    return
  }

  setFeedback(
    data?.result.status === 'noop' ? t.value.operator.noopInboxDiscard : t.value.operator.inboxDiscarded,
    'neutral'
  )
  await refreshAll()
}

async function acceptSuggestion(id: string, kind: OperatorSuggestionKind) {
  busyTargetId.value = id
  const { data, error } = await operatorApi.act({
    action: kind === 'task_candidate'
      ? 'suggestion.task_candidate.set_status'
      : 'suggestion.adaptation_candidate.set_status',
    target_type: kind === 'task_candidate' ? 'task_candidate' : 'adaptation_candidate',
    target_id: id,
    payload: { status: 'accepted' }
  })
  busyTargetId.value = null

  if (error) {
    setFeedback(error.details?.status === 409 ? t.value.operator.acceptConflict : error.message, 'error')
    return
  }

  setFeedback(
    data?.result.status === 'noop' ? t.value.operator.noopSuggestionAccepted : t.value.operator.suggestionAccepted,
    'neutral'
  )
  await refreshAll()
}

async function dismissSuggestion(id: string, kind: OperatorSuggestionKind) {
  busyTargetId.value = id
  const { data, error } = await operatorApi.act({
    action: kind === 'task_candidate'
      ? 'suggestion.task_candidate.set_status'
      : 'suggestion.adaptation_candidate.set_status',
    target_type: kind === 'task_candidate' ? 'task_candidate' : 'adaptation_candidate',
    target_id: id,
    payload: { status: 'dismissed' }
  })
  busyTargetId.value = null

  if (error) {
    setFeedback(error.details?.status === 409 ? t.value.operator.dismissConflict : error.message, 'error')
    return
  }

  setFeedback(
    data?.result.status === 'noop' ? t.value.operator.noopSuggestionDismissed : t.value.operator.suggestionDismissed,
    'neutral'
  )
  await refreshAll()
}

function priorityClass(priority: string) {
  const classes: Record<string, string> = {
    low: 'bg-gray-100 text-gray-700',
    medium: 'bg-blue-100 text-blue-700',
    high: 'bg-orange-100 text-orange-700',
    urgent: 'bg-red-100 text-red-700'
  }

  return classes[priority] || classes.medium
}

function priorityLabel(priority: string) {
  return t.value.priority[priority as keyof typeof t.value.priority] || priority
}

function suggestionKindLabel(kind: OperatorSuggestionKind) {
  return kind === 'task_candidate' ? t.value.operator.kindTaskCandidate : t.value.operator.kindAdaptation
}

function sourceLabel(source: string) {
  if (source.startsWith('operator:web')) return t.value.operator.sourceWeb
  if (source.startsWith('operator:telegram')) return t.value.operator.sourceTelegram
  return source
}

function calendarSourceLabel(source: string) {
  return source === 'apple_calendar' ? t.value.operator.calendarSourceApple : t.value.operator.calendarSourceOpti
}

function dueDateLabel(dateString: string) {
  const locale = currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US'
  return new Date(dateString).toLocaleString(locale, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

function calendarTimeLabel(start: string, end: string, allDay: boolean) {
  if (allDay) {
    return t.value.operator.allDay
  }

  const locale = currentLanguage.value === 'ru' ? 'ru-RU' : 'en-US'
  const startDate = new Date(start)
  const endDate = new Date(end)

  return `${startDate.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' })}–${endDate.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' })}`
}

function relativeTime(value: string) {
  const now = Date.now()
  const target = new Date(value).getTime()
  const diffMinutes = Math.max(0, Math.floor((now - target) / 60000))

  if (diffMinutes < 1) return t.value.time.justNow
  if (diffMinutes < 60) return t.value.time.minutesAgo.replace('{n}', String(diffMinutes))

  const diffHours = Math.floor(diffMinutes / 60)
  if (diffHours < 24) return t.value.time.hoursAgo.replace('{n}', String(diffHours))

  const diffDays = Math.floor(diffHours / 24)
  return t.value.time.daysAgo.replace('{n}', String(diffDays))
}

onMounted(async () => {
  await refreshAll()
})
</script>
