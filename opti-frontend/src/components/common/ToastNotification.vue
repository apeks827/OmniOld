<template>
  <div
    v-if="visible"
    class="fixed bottom-4 right-4 z-50 max-w-md w-full bg-white border border-gray-200 rounded-lg shadow-lg p-4"
    role="status"
    aria-live="polite"
  >
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0 flex-1">
        <p class="text-sm font-medium text-gray-900">
          {{ message }}
        </p>
        <router-link
          v-if="linkTo && linkText"
          :to="linkTo"
          class="mt-2 inline-flex text-sm font-medium text-blue-600 hover:text-blue-700"
        >
          {{ linkText }}
        </router-link>
      </div>
      <button
        type="button"
        class="text-gray-400 hover:text-gray-600"
        @click="$emit('close')"
      >
        <span class="sr-only">Close</span>
        <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  visible: boolean
  message: string
  linkTo?: string | null
  linkText?: string | null
}>()

defineEmits<{
  close: []
}>()
</script>
