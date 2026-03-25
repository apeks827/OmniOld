import type { ApiError } from '@/types/api';
import type { Task, TaskCreate, TaskUpdate, TaskListResponse } from '@/types/task';
import apiClient, { toApiError } from '@/api/client';

/**
 * Typed tasks API client
 */
export const tasksApi = {
  /**
   * Get list of tasks
   */
  async listTasks(
    statusFilter?: Task['status'],
    limit = 100,
    offset = 0
  ): Promise<{ data: TaskListResponse | null; error: ApiError | null }> {
    try {
      const params = new URLSearchParams();
      if (statusFilter) params.append('status_filter', statusFilter);
      params.append('limit', limit.toString());
      params.append('offset', offset.toString());

      const response = await apiClient.get<TaskListResponse>(`/api/v1/tasks?${params.toString()}`);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Get a single task by ID
   */
  async getTask(taskId: string): Promise<{ data: Task | null; error: ApiError | null }> {
    try {
      const response = await apiClient.get<Task>(`/api/v1/tasks/${taskId}`);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Create a new task
   */
  async createTask(taskData: TaskCreate): Promise<{ data: Task | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<Task>('/api/v1/tasks', taskData);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Update an existing task
   */
  async updateTask(taskId: string, taskData: Partial<TaskUpdate>): Promise<{ data: Task | null; error: ApiError | null }> {
    try {
      const response = await apiClient.patch<Task>(`/api/v1/tasks/${taskId}`, taskData);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Complete a task
   */
  async completeTask(taskId: string): Promise<{ data: Task | null; error: ApiError | null }> {
    try {
      const response = await apiClient.post<Task>(`/api/v1/tasks/${taskId}/complete`);
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  },

  /**
   * Delete a task
   */
  async deleteTask(taskId: string): Promise<{ success: boolean; error: ApiError | null }> {
    try {
      await apiClient.delete(`/api/v1/tasks/${taskId}`);
      return { success: true, error: null };
    } catch (error) {
      return { success: false, error: toApiError(error) };
    }
  },

  /**
   * Update task status (for Kanban drag-and-drop)
   */
  async updateTaskStatus(taskId: string, status: Task['status']): Promise<{ data: Task | null; error: ApiError | null }> {
    try {
      const response = await apiClient.patch<Task>(`/api/v1/tasks/${taskId}/status`, { status });
      return { data: response.data, error: null };
    } catch (error) {
      return { data: null, error: toApiError(error) };
    }
  }
};