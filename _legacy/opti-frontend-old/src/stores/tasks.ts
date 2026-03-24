import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import apiClient from '../api/client'
import type { Task, TaskCreate, TaskUpdate } from '../types'

export const useTaskStore = defineStore('tasks', () => {
  const tasks = ref<Task[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  const filters = ref<{ status: 'all' | 'active' | 'completed' }>({ status: 'all' })
  const sort = ref<{ field: 'title' | 'priority' | 'status' | 'created_at'; order: 'asc' | 'desc' }>({
    field: 'created_at',
    order: 'desc',
  })

  async function fetchTasks() {
    loading.value = true
    error.value = null
    try {
      const status = filters.value.status === 'active' ? 'captured' : filters.value.status
      const response = await apiClient.get<Task[]>('/tasks/', {
        params: status !== 'all' ? { status } : undefined,
      })
      tasks.value = response.data
    } catch (e: any) {
      error.value = e?.response?.data?.detail || e.message || 'Failed to fetch tasks'
    } finally {
      loading.value = false
    }
  }

  async function createTask(taskData: TaskCreate) {
    loading.value = true
    error.value = null
    try {
      const payload: TaskCreate = {
        title: taskData.title,
        description: taskData.description,
        priority: taskData.priority ?? 3,
        due_date: taskData.due_date,
        tags: taskData.tags ?? [],
        source: taskData.source ?? 'user_input',
        ownership_class: taskData.ownership_class ?? 'user_direct',
        project_id: taskData.project_id,
        parent_task_id: taskData.parent_task_id,
        estimated_duration: taskData.estimated_duration,
      }
      const response = await apiClient.post<Task>('/tasks/', payload)
      tasks.value.unshift(response.data)
      return response.data
    } catch (e: any) {
      error.value = e?.response?.data?.detail || e.message || 'Failed to create task'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function updateTask(id: string, taskData: TaskUpdate) {
    loading.value = true
    error.value = null
    try {
      const response = await apiClient.patch<Task>(`/tasks/${id}`, taskData)
      const index = tasks.value.findIndex((t) => t.id === id)
      if (index !== -1) tasks.value[index] = response.data
      return response.data
    } catch (e: any) {
      error.value = e?.response?.data?.detail || e.message || 'Failed to update task'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function completeTask(id: string) {
    loading.value = true
    error.value = null
    try {
      const response = await apiClient.post<Task>(`/tasks/${id}/complete`)
      const index = tasks.value.findIndex((t) => t.id === id)
      if (index !== -1) tasks.value[index] = response.data
      return response.data
    } catch (e: any) {
      error.value = e?.response?.data?.detail || e.message || 'Failed to complete task'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function deleteTask(id: string) {
    loading.value = true
    error.value = null
    try {
      await apiClient.delete(`/tasks/${id}`)
      tasks.value = tasks.value.filter((t) => t.id !== id)
    } catch (e: any) {
      error.value = e?.response?.data?.detail || e.message || 'Failed to delete task'
      throw e
    } finally {
      loading.value = false
    }
  }

  function setFilters(newFilters: { status: 'all' | 'active' | 'completed' }) {
    filters.value = newFilters
  }

  function setSort(newSort: { field: 'title' | 'priority' | 'status' | 'created_at'; order: 'asc' | 'desc' }) {
    sort.value = newSort
  }

  const visibleTasks = computed(() => {
    let result = [...tasks.value]

    if (filters.value.status === 'active') {
      result = result.filter((t) => t.status !== 'completed' && t.status !== 'cancelled')
    } else if (filters.value.status === 'completed') {
      result = result.filter((t) => t.status === 'completed')
    }

    result.sort((a, b) => {
      const direction = sort.value.order === 'asc' ? 1 : -1
      const field = sort.value.field

      if (field === 'priority') return (a.priority - b.priority) * direction
      if (field === 'title') return a.title.localeCompare(b.title) * direction
      if (field === 'status') return a.status.localeCompare(b.status) * direction
      return (new Date(a.created_at).getTime() - new Date(b.created_at).getTime()) * direction
    })

    return result
  })

  const stats = computed(() => {
    const total = tasks.value.length
    const completed = tasks.value.filter((t) => t.status === 'completed').length
    const pending = tasks.value.filter((t) => t.status !== 'completed' && t.status !== 'cancelled').length
    return { total, completed, pending }
  })

  return {
    tasks,
    visibleTasks,
    loading,
    error,
    filters,
    sort,
    fetchTasks,
    createTask,
    updateTask,
    completeTask,
    deleteTask,
    setFilters,
    setSort,
    stats,
  }
})
