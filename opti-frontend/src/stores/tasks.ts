import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { tasksApi } from '@/api/tasks';
import type { Task, TaskCreate, TaskUpdate } from '@/types/task';
import type { ApiError } from '@/types/api';

export const useTasksStore = defineStore('tasks', () => {
  // State
  const loading = ref(false);
  const error = ref<ApiError | null>(null);
  const tasks = ref<Task[]>([]);
  const currentTask = ref<Task | null>(null);
  const total = ref(0);

  // Computed
  const pendingTasks = computed(() => tasks.value.filter(task => task.status === 'pending'));
  const completedTasks = computed(() => tasks.value.filter(task => task.status === 'completed'));
  const hasTasks = computed(() => tasks.value.length > 0);

  // Actions
  const fetchTasks = async (statusFilter?: Task['status'], limit = 100, offset = 0) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await tasksApi.listTasks(statusFilter, limit, offset);
      
      if (apiError) {
        error.value = apiError;
        return;
      }

      if (data) {
        tasks.value = data.tasks;
        total.value = data.total;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to fetch tasks',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const fetchTaskById = async (taskId: string) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await tasksApi.getTask(taskId);
      
      if (apiError) {
        error.value = apiError;
        return;
      }

      if (data) {
        currentTask.value = data;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to fetch task',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const createTask = async (taskData: TaskCreate) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await tasksApi.createTask(taskData);
      
      if (apiError) {
        error.value = apiError;
        return null;
      }

      if (data) {
        tasks.value.unshift(data);
        total.value += 1;
        return data;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to create task',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const updateTask = async (taskId: string, taskData: Partial<TaskUpdate>) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await tasksApi.updateTask(taskId, taskData);
      
      if (apiError) {
        error.value = apiError;
        return null;
      }

      if (data) {
        // Update the task in the list
        const index = tasks.value.findIndex(t => t.id === taskId);
        if (index !== -1) {
          tasks.value[index] = data;
        }
        
        // Update current task if it's the same
        if (currentTask.value && currentTask.value.id === taskId) {
          currentTask.value = data;
        }
        
        return data;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to update task',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const completeTask = async (taskId: string) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await tasksApi.completeTask(taskId);
      
      if (apiError) {
        error.value = apiError;
        return null;
      }

      if (data) {
        // Update the task in the list
        const index = tasks.value.findIndex(t => t.id === taskId);
        if (index !== -1) {
          tasks.value[index] = data;
        }
        
        // Update current task if it's the same
        if (currentTask.value && currentTask.value.id === taskId) {
          currentTask.value = data;
        }
        
        return data;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to complete task',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const deleteTask = async (taskId: string) => {
    loading.value = true;
    error.value = null;

    try {
      const { success, error: apiError } = await tasksApi.deleteTask(taskId);
      
      if (apiError) {
        error.value = apiError;
        return false;
      }

      if (success) {
        // Remove the task from the list
        tasks.value = tasks.value.filter(t => t.id !== taskId);
        total.value -= 1;
        return true;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to delete task',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  const updateTaskStatus = async (taskId: string, status: Task['status']) => {
    loading.value = true;
    error.value = null;

    try {
      const { data, error: apiError } = await tasksApi.updateTaskStatus(taskId, status);
      
      if (apiError) {
        error.value = apiError;
        return null;
      }

      if (data) {
        // Update the task in the list
        const index = tasks.value.findIndex(t => t.id === taskId);
        if (index !== -1) {
          tasks.value[index] = data;
        }
        
        // Update current task if it's the same
        if (currentTask.value && currentTask.value.id === taskId) {
          currentTask.value = data;
        }
        
        return data;
      }
    } catch (err) {
      error.value = {
        code: 'unexpected_error',
        message: 'Failed to update task status',
        details: {}
      };
    } finally {
      loading.value = false;
    }
  };

  // Reset error
  const clearError = () => {
    error.value = null;
  };

  // Reset store
  const reset = () => {
    loading.value = false;
    error.value = null;
    tasks.value = [];
    currentTask.value = null;
    total.value = 0;
  };

  return {
    // State
    loading,
    error,
    tasks,
    currentTask,
    total,

    // Computed
    pendingTasks,
    completedTasks,
    hasTasks,

    // Actions
    fetchTasks,
    fetchTaskById,
    createTask,
    updateTask,
    completeTask,
    deleteTask,
    updateTaskStatus,
    clearError,
    reset
  };
});