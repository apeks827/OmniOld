<template>
  <div class="min-h-screen bg-gray-50">
    <!-- Top Navigation -->
    <TopBar />
    
    <div class="flex">
      <!-- Sidebar -->
      <SidebarNav />
      
      <!-- Main Content -->
      <main class="flex-1">
        <slot />
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import TopBar from './TopBar.vue'
import SidebarNav from './SidebarNav.vue'
</script>