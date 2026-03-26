import type { Translations } from './index'

export const en: Translations = {
  inbox: {
    title: 'Inbox',
    quickCapture: {
      placeholder: 'What needs to be done?',
      addButton: 'Add',
      addingButton: 'Adding...',
      statusCapturing: 'Capturing...',
      statusEnriching: 'Processing...',
      statusMaterializing: 'Creating task...',
      successCreated: 'Task created!',
      successSavedForReview: 'Saved for review',
      errorPrefix: 'Failed:'
    },
    itemCount: {
      singular: 'item',
      plural: 'items'
    },
    refresh: 'Refresh',
    loading: 'Loading inbox...',
    errorTitle: 'Failed to load inbox',
    errorDismiss: 'Dismiss',
    emptyTitle: 'All caught up!',
    emptyDescription: 'Your inbox is empty. Capture a new idea using the quick capture bar.',
    badges: {
      ai: 'AI',
      fallback: 'Fallback'
    },
    bulkActions: {
      reEnrich: 'Re-enrich',
      deleteSelected: 'Delete Selected',
      materializeSelected: 'Materialize Selected',
      reEnrichSelected: 'Re-enrich Selected',
      confirmDelete: 'Delete {count} selected items? This cannot be undone.',
      confirmMaterialize: 'Create tasks from {count} selected items?',
      confirmReEnrich: 'Re-enrich {count} selected items?'
    }
  },
  tasks: {
    boardTitle: 'Task Board',
    refresh: 'Refresh',
    loading: 'Loading tasks...',
    errorTitle: 'Failed to load tasks',
    errorDismiss: 'Dismiss',
    emptyTitle: 'No tasks yet',
    emptyDescription: 'Create your first task to get started.',
    status: {
      pending: 'Pending',
      inProgress: 'In Progress',
      completed: 'Completed',
      cancelled: 'Cancelled'
    },
    column: {
      emptyPending: 'No pending tasks',
      emptyInProgress: 'No tasks in progress',
      emptyCompleted: 'No completed tasks',
      emptyCancelled: 'No cancelled tasks'
    }
  },
  materialize: {
    title: 'Create Task from Inbox',
    closeButton: 'Close',
    originalText: 'Original Text',
    noTextAvailable: 'No text available',
    aiDraftTitle: 'AI-Generated Draft',
    editDetailsTitle: 'Edit Task Details',
    taskTitleLabel: 'Task Title',
    taskTitleRequired: '*',
    taskTitlePlaceholder: 'Enter task title',
    taskTitleError: 'Title is required',
    descriptionLabel: 'Description',
    descriptionPlaceholder: 'Optional task description',
    priorityLabel: 'Priority',
    dueDateLabel: 'Due Date',
    durationLabel: 'Duration (minutes)',
    durationPlaceholder: 'e.g., 30, 60, 90',
    cancelButton: 'Cancel',
    createButton: 'Accept & Create Task',
    creatingButton: 'Creating...'
  },
  settings: {
    title: 'Settings',
    subtitle: 'Manage your user preferences and application settings.',
    appearance: {
      title: 'Appearance',
      theme: 'Theme'
    },
    theme: {
      system: 'System (Auto)',
      light: 'Light',
      dark: 'Dark'
    },
    notifications: {
      title: 'Notifications',
      enable: 'Enable notifications'
    },
    language: {
      title: 'Language',
      label: 'Language'
    },
    languageOptions: {
      russian: 'Russian',
      english: 'English'
    },
    dateTime: {
      title: 'Date & Time',
      dateFormat: 'Date Format',
      timeFormat: 'Time Format'
    },
    timeFormat: {
      h24: '24-hour',
      h12: '12-hour (AM/PM)'
    }
  },
  priority: {
    low: 'Low',
    medium: 'Medium',
    high: 'High',
    urgent: 'Urgent'
  },
  common: {
    save: 'Save',
    cancel: 'Cancel',
    delete: 'Delete',
    edit: 'Edit',
    close: 'Close',
    confirm: 'Confirm',
    back: 'Back',
    next: 'Next',
    done: 'Done',
    loading: 'Loading...',
    saving: 'Saving...',
    processing: 'Processing...',
    pleaseWait: 'Please wait...',
    noData: 'No data',
    noResults: 'No results',
    comingSoon: 'Coming soon',
    error: 'Error',
    errorOccurred: 'An error occurred',
    tryAgain: 'Try again',
    contactSupport: 'Contact support',
    viewAll: 'View all',
    selected: 'selected',
    deselect: 'Clear selection'
  },
  validation: {
    required: 'This field is required',
    invalidFormat: 'Invalid format',
    tooShort: 'Value is too short',
    tooLong: 'Value is too long'
  },
  time: {
    justNow: 'just now',
    minutesAgo: '{n}m ago',
    hoursAgo: '{n}h ago',
    daysAgo: '{n}d ago',
    weeksAgo: '{n}w ago'
  },
  calendar: {
    title: 'Calendar',
    subtitle: 'Manage your schedule and appointments',
    loading: 'Loading calendar slots...',
    emptyTitle: 'No calendar slots',
    emptyDescription: 'Create your first calendar slot to start scheduling your time and appointments.',
    errorTitle: 'Error loading calendar',
    newSlot: 'New Slot',
    editSlot: 'Edit Slot',
    titleLabel: 'Title',
    titlePlaceholder: 'Meeting title',
    descriptionLabel: 'Description',
    descriptionPlaceholder: 'Optional details...',
    startTimeLabel: 'Start Time',
    endTimeLabel: 'End Time',
    locationLabel: 'Location',
    locationPlaceholder: 'Conference Room A',
    allDayLabel: 'All day event',
    createButton: 'Create Slot',
    updateButton: 'Update Slot',
    cancelButton: 'Cancel',
    deleteButton: 'Delete Event',
    confirmDelete: 'Delete event "{title}"? This action cannot be undone.',
    eventDeleted: 'Event deleted',
    eventNotFound: 'Event no longer exists',
    timeline: 'Timeline',
    noEventsToday: 'No events for this day',
    today: 'Today',
    previousDay: 'Previous day',
    nextDay: 'Next day',
    dragToReschedule: 'Drag to reschedule',
    dragBottomEdgeToResize: 'Drag the bottom edge to resize duration',
    rescheduleFailed: 'Failed to reschedule event',
    allDayEvents: 'All-day events',
    allDayNotDraggable: 'All-day events can\'t be dragged',
    cannotDragOutsideDay: 'Can\'t move event outside the current day',
    overlapWarning: 'Warning: event overlaps another one'
  },
  suggestions: {
    title: 'Adaptive Suggestions',
    subtitle: 'Execution analysis and improvement recommendations',
    loading: 'Loading analysis...',
    generating: 'Generating analysis...',
    noReview: 'No analysis created for this date yet',
    generateButton: 'Generate Analysis',
    refreshButton: 'Refresh',
    explanation: 'Explanation',
    adaptationCandidates: 'Adaptation Suggestions',
    taskCandidates: 'Suggested Tasks',
    noCandidates: 'No active suggestions',
    accept: 'Accept',
    dismiss: 'Dismiss',
    accepted: 'Accepted',
    dismissed: 'Dismissed',
    pending: 'Pending',
    viewTask: 'View Task',
    viewCalendarSlot: 'View Calendar Slot',
    calendarSlotOpened: 'Opened the materialized calendar slot.',
    cannotAccept: 'Cannot auto-accept',
    cannotAcceptHint: 'This adaptation can be reviewed, but automatic acceptance is not available yet.',
    bottlenecks: {
      capacity_mismatch: 'Capacity Mismatch',
      focus_fragmentation: 'Focus Fragmentation',
      unexpected_meetings: 'Unexpected Meetings',
      low_energy_afternoon: 'Low Energy Afternoon',
      overestimation: 'Overestimation',
      switching_overload: 'Switching Overload',
      admin_leakage: 'Administrative Leakage',
      unexpected_events: 'Unexpected Events',
      procrastination: 'Procrastination',
      technical_blocks: 'Technical Blocks'
    },
    candidateKinds: {
      reduce_scope: 'Reduce Scope',
      schedule_buffer: 'Schedule Buffer',
      increase_energy: 'Increase Energy',
      delegate_task: 'Delegate Task',
      create_min_viable_version: 'Create Minimal Version',
      task_to_calendar: 'Reserve Calendar Time'
    },
    priority: {
      low: 'Low',
      medium: 'Medium',
      high: 'High'
    }
  },
  dashboard: {
    title: 'Dashboard',
    subtitle: 'Overview of your tasks and productivity',
    totalTasks: 'Total Tasks',
    pending: 'Pending',
    completed: 'Completed',
    recentTasks: 'Recent Tasks',
    loadingTasks: 'Loading recent tasks...',
    noTasksTitle: 'No tasks yet',
    noTasksDescription: 'Create your first task to start organizing your workflow and tracking your progress.',
    createTask: 'Create Task'
  },
  orchestration: {
    title: 'Daily Orchestration',
    subtitle: 'Status and history for automatic daily runs',
    loading: 'Loading orchestration status...',
    refreshButton: 'Refresh',
    latestRun: 'Latest run',
    recentRuns: 'Recent runs',
    runDetail: 'Run detail',
    noRunsTitle: 'No runs yet',
    noRunsDescription: 'The daily pipeline is scheduled externally and will appear here after the first app-visible run.',
    status: {
      pending: 'Pending',
      running: 'Running',
      completed: 'Completed',
      failed: 'Failed',
      cancelled: 'Cancelled',
      blocked: 'Blocked',
      skipped: 'Skipped'
    },
    schedule: 'Schedule',
    scheduledAt: 'Scheduled for {time}',
    pipeline: 'Pipeline',
    scope: 'Scope',
    started: 'Started',
    finished: 'Finished',
    duration: 'Duration',
    steps: 'Steps',
    stepsProgress: '{completed} of {total}',
    stepsProgressShort: '{completed}/{total}',
    stepsFailedCount: '{count} failed',
    stepsBlockedCount: '{count} blocked',
    failedIn: 'Failed in: {step}',
    runningStep: 'Running: {step}',
    completedSuccessfully: 'Completed successfully',
    viewDetails: 'View details',
    stepName: 'Step',
    stepStatus: 'Status',
    stepDuration: 'Duration',
    stepSummary: 'Summary',
    attempts: 'Attempts',
    attemptNumber: 'Attempt {number}',
    errorCode: 'Error code',
    errorMessage: 'Error message',
    blockedReason: 'Did not run because an earlier step failed.',
    noSteps: 'No steps',
    durationSeconds: '{seconds}s',
    durationMinutes: '{minutes}m',
    durationMinutesSeconds: '{minutes}m {seconds}s',
    trigger: 'Trigger',
    triggerSystemd: 'systemd',
    triggerManual: 'Manual',
    triggerCli: 'CLI',
    stepLabels: {
      inbox_batch: 'Inbox processing',
      task_scoring: 'Task scoring',
      daily_explanation: 'Daily explanation',
      adaptive_suggestions: 'Adaptive suggestions',
      daily_review: 'Daily review'
    },
    metricLabels: {
      processed: 'Processed',
      failed: 'Failed',
      skipped: 'Skipped',
      scored: 'Scored',
      top_score: 'Top score',
      bottleneck: 'Bottleneck',
      confidence: 'Confidence',
      adaptations: 'Adaptations',
      tasks: 'Tasks',
      review_id: 'Review ID',
      mode: 'Mode'
    },
    summaryHeadlines: {
      inboxProcessed: 'Processed inbox items: {count}',
      tasksScored: 'Scored tasks: {count}',
      bottleneckIdentified: 'Identified bottleneck: {value}',
      dailyExplanationGenerated: 'Generated daily explanation',
      suggestionsGenerated: 'Generated adaptations: {adaptations}, tasks: {tasks}',
      dailyReviewCreated: 'Created daily review',
      dailyReviewUpdated: 'Updated daily review',
      stepCompleted: 'Step completed'
    }
  }
}
