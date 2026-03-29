<template>
  <div>
    <AppShell v-if="!isAuthRequiredPage">
      <router-view />
    </AppShell>
    <router-view v-else />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import AppShell from '@/shell/AppShell.vue'
import { useTheme } from '@/composables/useTheme'

const route = useRoute()
const { initTheme } = useTheme()

const isAuthRequiredPage = computed(() => route.name === 'AuthRequired')

onMounted(() => {
  initTheme()
})
</script>