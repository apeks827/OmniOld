export interface Task {
  id: string
  user_id: string
  title: string
  description?: string
  status: string
  priority: number
  estimated_duration?: number
  actual_duration?: number
  created_at: string
  updated_at: string
  completed_at?: string
  due_date?: string
  source: string
  source_ref?: string
  ownership_class: string
  parent_task_id?: string
  project_id?: string
  tags: string[]
  metadata?: any
}

export interface TaskCreate {
  title: string
  description?: string
  priority?: number
  estimated_duration?: number
  due_date?: string
  tags?: string[]
  source?: string
  project_id?: string
  parent_task_id?: string
  ownership_class?: string
}

export interface TaskUpdate {
  title?: string
  description?: string
  status?: string
  priority?: number
  estimated_duration?: number
  actual_duration?: number
  due_date?: string
  tags?: string[]
  project_id?: string
  parent_task_id?: string
}

export interface CalendarSlot {
  id: number
  task_id?: number
  start_time: string
  end_time: string
  title: string
  description?: string
}

export interface User {
  id: number
  username: string
  email: string
}
