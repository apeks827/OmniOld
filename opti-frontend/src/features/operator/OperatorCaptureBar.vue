<template>
  <div class="rounded-2xl border border-gray-200 bg-white p-4 shadow-sm sm:p-5">
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
      <div class="min-w-0 flex-1">
        <label for="operator-capture-input" class="sr-only">{{ t.operator.captureLabel }}</label>
        <input
          id="operator-capture-input"
          v-model="inputText"
          type="text"
          :placeholder="t.operator.capturePlaceholder"
          class="w-full rounded-xl border border-gray-300 bg-white px-4 py-3 text-sm text-gray-900 placeholder:text-gray-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100 disabled:cursor-not-allowed disabled:bg-gray-50"
          :disabled="busy"
          @keyup.enter="submit"
        />
      </div>

      <button
        type="button"
        class="inline-flex items-center justify-center rounded-xl bg-blue-600 px-4 py-3 text-sm font-medium text-white shadow-sm transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-blue-300"
        :disabled="busy || !inputText.trim()"
        @click="submit"
      >
        <svg
          v-if="busy"
          class="mr-2 h-4 w-4 animate-spin"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h5M20 20v-5h-5M5.64 18.36A9 9 0 104.22 7.5" />
        </svg>
        {{ busy ? t.operator.captureSubmitting : t.operator.captureAction }}
      </button>
    </div>

    <p v-if="feedback" class="mt-3 text-sm" :class="feedbackToneClass">
      {{ feedback }}
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { operatorApi } from '@/api/operator'
import { useLanguage } from '@/composables/useLanguage'

const emit = defineEmits<{
  captured: []
}>()

const { t } = useLanguage()

const inputText = ref('')
const busy = ref(false)
const feedback = ref('')
const feedbackTone = ref<'neutral' | 'success' | 'error'>('neutral')

const feedbackToneClass = computed(() => {
  const classes = {
    neutral: 'text-gray-500',
    success: 'text-green-700',
    error: 'text-red-700'
  }

  return classes[feedbackTone.value]
})

async function submit() {
  if (!inputText.value.trim() || busy.value) {
    return
  }

  busy.value = true
  feedback.value = ''

  const { data, error } = await operatorApi.capture(inputText.value.trim(), 'web')

  if (error) {
    feedbackTone.value = 'error'
    feedback.value = `${t.value.operator.captureErrorPrefix} ${error.message}`
    busy.value = false
    return
  }

  inputText.value = ''
  feedbackTone.value = 'success'
  feedback.value = data?.duplicate_of
    ? t.value.operator.captureDuplicate
    : t.value.operator.captureSaved

  busy.value = false
  emit('captured')
}
</script>
