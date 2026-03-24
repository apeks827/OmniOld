<template>
  <div class="min-h-screen bg-gray-50">
    <!-- Top Navigation -->
    <TopBar />
    
    <div class="flex pb-16 md:pb-0">
      <!-- Sidebar -->
      <SidebarNav />
      
      <!-- Main Content -->
      <main class="flex-1 md:ml-0 transition-all duration-300 ease-in-out">
        <slot />
      </main>
    </div>
    
    <!-- Mobile Bottom Navigation -->
    <MobileBottomNav />
  </div>
</template>

<script setup lang="ts">
import TopBar from './TopBar.vue'
import SidebarNav from './SidebarNav.vue'
import MobileBottomNav from './MobileBottomNav.vue'
</script>