import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useUiStore = defineStore('ui', () => {
  const activeRoute = ref<string>('Home')
  const sidebarOpen = ref(false)

  function setActiveRoute(routeName: string) {
    activeRoute.value = routeName
  }

  function toggleSidebar() {
    sidebarOpen.value = !sidebarOpen.value
  }

  return {
    activeRoute,
    sidebarOpen,
    setActiveRoute,
    toggleSidebar
  }
})