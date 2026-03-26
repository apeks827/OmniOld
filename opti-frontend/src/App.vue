<template>
  <div>
    <AppShell>
      <router-view />
    </AppShell>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import AppShell from '@/shell/AppShell.vue'
import { useTheme } from '@/composables/useTheme'

const { initTheme } = useTheme()

onMounted(() => {
  initTheme()
})
</script>