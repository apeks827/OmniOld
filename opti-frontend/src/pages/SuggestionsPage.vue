<template>
  <div class="py-6">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div class="md:flex md:items-center md:justify-between mb-8">
        <div class="flex-1 min-w-0">
          <h1 class="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            AI Suggestions
          </h1>
          <p class="mt-2 text-sm text-gray-500">
            Smart recommendations to optimize your productivity and workflow
          </p>
        </div>
      </div>

      <div class="mt-8">
        <SuggestionList />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import SuggestionList from '@/features/suggestions/SuggestionList.vue'
</script>