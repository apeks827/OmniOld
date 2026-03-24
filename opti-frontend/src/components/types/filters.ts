export interface TaskFiltersProps {
  // No props needed for now, but we can extend if necessary
}

export interface TaskFiltersEmits {
  (e: 'update:filters', filters: { status: string }): void
  (e: 'update:sort', sort: { field: string; order: string }): void
  (e: 'open-create-modal'): void
}