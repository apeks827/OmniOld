/**
 * Task status enum
 */
export type TaskStatus = 'pending' | 'in_progress' | 'completed' | 'cancelled';

/**
 * Task priority enum
 */
export type TaskPriority = 'low' | 'medium' | 'high' | 'urgent';

/**
 * Task model
 */
export interface Task {
  id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: TaskPriority;
  due_date: string | null;
  completed_at: string | null;
  estimated_duration_minutes: number | null;
  tags: string[] | null;
  created_at: string;
  updated_at: string;
}

/**
 * Schema for creating a new task
 */
export interface TaskCreate {
  title: string;
  description?: string | null;
  status?: TaskStatus;
  priority?: TaskPriority;
  due_date?: string | null;
  estimated_duration_minutes?: number | null;
  tags?: string[] | null;
}

/**
 * Schema for updating a task
 */
export interface TaskUpdate {
  title?: string;
  description?: string | null;
  status?: TaskStatus;
  priority?: TaskPriority;
  due_date?: string | null;
  completed_at?: string | null;
  estimated_duration_minutes?: number | null;
  tags?: string[] | null;
}

/**
 * Schema for task response
 */
export interface TaskResponse extends Task {
  // Same as Task interface
}

/**
 * Schema for list of tasks response
 */
export interface TaskListResponse {
  tasks: TaskResponse[];
  total: number;
  limit: number;
  offset: number;
}