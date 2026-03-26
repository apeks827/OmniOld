export const ru = {
  inbox: {
    title: "Входящие",
    quickCapture: {
      placeholder: "Что нужно сделать?",
      addButton: "Добавить",
      addingButton: "Добавление...",
      statusCapturing: "Сохраняем...",
      statusEnriching: "Обрабатываем...",
      statusMaterializing: "Создаём задачу...",
      successCreated: "Задача создана!",
      successSavedForReview: "Сохранено для проверки",
      errorPrefix: "Ошибка:"
    },
    itemCount: {
      singular: "элемент",
      plural: "элементов"
    },
    refresh: "Обновить",
    loading: "Загрузка входящих...",
    errorTitle: "Не удалось загрузить входящие",
    errorDismiss: "Закрыть",
    emptyTitle: "Всё разобрано!",
    emptyDescription: "Входящие пусты. Добавьте новую идею через строку быстрого ввода.",
    badges: {
      ai: "AI",
      fallback: "Fallback"
    },
    bulkActions: {
      reEnrich: "Переобогатить",
      deleteSelected: "Удалить выбранные",
      materializeSelected: "Создать задачи из выбранных",
      reEnrichSelected: "Переобогатить выбранные",
      confirmDelete: "Удалить {count} выбранных элементов? Это действие нельзя отменить.",
      confirmMaterialize: "Создать задачи из {count} выбранных элементов?",
      confirmReEnrich: "Переобогатить {count} выбранных элементов?"
    }
  },
  tasks: {
    boardTitle: "Доска задач",
    refresh: "Обновить",
    loading: "Загрузка задач...",
    errorTitle: "Не удалось загрузить задачи",
    errorDismiss: "Закрыть",
    emptyTitle: "Задач пока нет",
    emptyDescription: "Создайте первую задачу, чтобы начать работу.",
    status: {
      pending: "Ожидает",
      inProgress: "В работе",
      completed: "Завершено",
      cancelled: "Отменено"
    },
    column: {
      emptyPending: "Нет задач в ожидании",
      emptyInProgress: "Нет задач в работе",
      emptyCompleted: "Нет завершённых задач",
      emptyCancelled: "Нет отменённых задач"
    }
  },
  materialize: {
    title: "Создать задачу из входящих",
    closeButton: "Закрыть",
    originalText: "Исходный текст",
    noTextAvailable: "Текст отсутствует",
    aiDraftTitle: "Черновик от ИИ",
    editDetailsTitle: "Редактировать детали задачи",
    taskTitleLabel: "Название задачи",
    taskTitleRequired: "*",
    taskTitlePlaceholder: "Введите название задачи",
    taskTitleError: "Название обязательно",
    descriptionLabel: "Описание",
    descriptionPlaceholder: "Дополнительное описание задачи",
    priorityLabel: "Приоритет",
    dueDateLabel: "Срок выполнения",
    durationLabel: "Длительность (минуты)",
    durationPlaceholder: "например, 30, 60, 90",
    cancelButton: "Отменить",
    createButton: "Принять и создать задачу",
    creatingButton: "Создание..."
  },
  settings: {
    title: "Настройки",
    subtitle: "Управление предпочтениями и настройками приложения.",
    appearance: {
      title: "Внешний вид",
      theme: "Тема"
    },
    theme: {
      system: "Системная (авто)",
      light: "Светлая",
      dark: "Тёмная"
    },
    notifications: {
      title: "Уведомления",
      enable: "Включить уведомления"
    },
    language: {
      title: "Язык",
      label: "Язык интерфейса"
    },
    languageOptions: {
      russian: "Русский",
      english: "English"
    },
    dateTime: {
      title: "Дата и время",
      dateFormat: "Формат даты",
      timeFormat: "Формат времени"
    },
    timeFormat: {
      h24: "24-часовой",
      h12: "12-часовой (AM/PM)"
    }
  },
  priority: {
    low: "Низкий",
    medium: "Средний",
    high: "Высокий",
    urgent: "Срочно"
  },
  common: {
    save: "Сохранить",
    cancel: "Отменить",
    delete: "Удалить",
    edit: "Редактировать",
    close: "Закрыть",
    confirm: "Подтвердить",
    back: "Назад",
    next: "Далее",
    done: "Готово",
    loading: "Загрузка...",
    saving: "Сохранение...",
    processing: "Обработка...",
    pleaseWait: "Подождите...",
    noData: "Нет данных",
    noResults: "Ничего не найдено",
    comingSoon: "Скоро",
    error: "Ошибка",
    errorOccurred: "Произошла ошибка",
    tryAgain: "Попробовать снова",
    contactSupport: "Обратитесь в поддержку",
    viewAll: "Смотреть все",
    selected: "выбрано",
    deselect: "Снять выделение"
  },
  validation: {
    required: "Обязательное поле",
    invalidFormat: "Неверный формат",
    tooShort: "Слишком короткое значение",
    tooLong: "Слишком длинное значение"
  },
  time: {
    justNow: "только что",
    minutesAgo: "{n} мин назад",
    hoursAgo: "{n} ч назад",
    daysAgo: "{n} д назад",
    weeksAgo: "{n} нед назад"
  },
  calendar: {
    title: "Календарь",
    subtitle: "Управление расписанием и встречами",
    loading: "Загрузка слотов календаря...",
    emptyTitle: "Нет событий в календаре",
    emptyDescription: "Создайте первое событие, чтобы начать планировать время и встречи.",
    errorTitle: "Ошибка загрузки календаря",
    newSlot: "Новое событие",
    editSlot: "Редактировать событие",
    titleLabel: "Название",
    titlePlaceholder: "Название встречи",
    descriptionLabel: "Описание",
    descriptionPlaceholder: "Дополнительные детали...",
    startTimeLabel: "Время начала",
    endTimeLabel: "Время окончания",
    locationLabel: "Место",
    locationPlaceholder: "Конференц-зал А",
    allDayLabel: "Весь день",
    createButton: "Создать событие",
    updateButton: "Обновить событие",
    cancelButton: "Отмена",
    deleteButton: "Удалить событие",
    confirmDelete: "Удалить событие \"{title}\"? Это действие нельзя отменить.",
    eventDeleted: "Событие удалено",
    eventNotFound: "Событие больше не существует",
    timeline: "Расписание",
    noEventsToday: "Нет событий на этот день",
    today: "Сегодня",
    previousDay: "Предыдущий день",
    nextDay: "Следующий день",
    dragToReschedule: "Перетащите для изменения времени",
    dragBottomEdgeToResize: "Потяните нижний край, чтобы изменить длительность",
    rescheduleFailed: "Не удалось изменить время события",
    allDayEvents: "События на весь день",
    allDayNotDraggable: "События на весь день нельзя перетаскивать",
    cannotDragOutsideDay: "Нельзя переместить событие за пределы текущего дня",
    overlapWarning: "Внимание: событие пересекается с другим"
  },
  suggestions: {
    title: "Адаптивные рекомендации",
    subtitle: "Анализ выполнения и предложения по улучшению",
    loading: "Загрузка анализа...",
    generating: "Генерация анализа...",
    noReview: "Анализ для этой даты ещё не создан",
    generateButton: "Создать анализ",
    refreshButton: "Обновить",
    explanation: "Объяснение",
    adaptationCandidates: "Предложения по адаптации",
    taskCandidates: "Предложенные задачи",
    noCandidates: "Нет активных предложений",
    accept: "Принять",
    dismiss: "Отклонить",
    accepted: "Принято",
    dismissed: "Отклонено",
    pending: "Ожидает",
    viewTask: "Открыть задачу",
    viewCalendarSlot: "Открыть слот календаря",
    calendarSlotOpened: "Открыт материализованный слот календаря.",
    cannotAccept: "Нельзя принять автоматически",
    cannotAcceptHint: "Эту адаптацию пока можно только просмотреть — автоматическое принятие недоступно.",
    bottlenecks: {
      capacity_mismatch: "Несоответствие объёма",
      focus_fragmentation: "Фрагментация фокуса",
      unexpected_meetings: "Незапланированные встречи",
      low_energy_afternoon: "Низкая энергия после обеда",
      overestimation: "Переоценка возможностей",
      switching_overload: "Перегрузка переключениями",
      admin_leakage: "Административная утечка",
      unexpected_events: "Непредвиденные события",
      procrastination: "Прокрастинация",
      technical_blocks: "Технические блоки"
    },
    candidateKinds: {
      reduce_scope: "Сократить объём",
      schedule_buffer: "Добавить буфер",
      increase_energy: "Повысить энергию",
      delegate_task: "Делегировать задачу",
      create_min_viable_version: "Создать минимальную версию"
    },
    priority: {
      low: "Низкий",
      medium: "Средний",
      high: "Высокий"
    }
  },
  dashboard: {
    title: "Панель",
    subtitle: "Обзор ваших задач и продуктивности",
    totalTasks: "Всего задач",
    pending: "В ожидании",
    completed: "Завершено",
    recentTasks: "Недавние задачи",
    loadingTasks: "Загрузка недавних задач...",
    noTasksTitle: "Задач пока нет",
    noTasksDescription: "Создайте первую задачу, чтобы начать организовывать работу и отслеживать прогресс.",
    createTask: "Создать задачу"
  },
  orchestration: {
    title: "Ежедневная оркестрация",
    subtitle: "Статус и история автоматических запусков",
    loading: "Загрузка статуса оркестрации...",
    refreshButton: "Обновить",
    latestRun: "Последний запуск",
    recentRuns: "Недавние запуски",
    runDetail: "Детали запуска",
    noRunsTitle: "Запусков пока нет",
    noRunsDescription: "Ежедневный пайплайн запускается автоматически и появится здесь после первого выполнения.",
    status: {
      pending: "Ожидает",
      running: "Выполняется",
      completed: "Завершено",
      failed: "Ошибка",
      cancelled: "Отменено",
      blocked: "Заблокировано",
      skipped: "Пропущено"
    },
    schedule: "Расписание",
    scheduledAt: "Запланировано на {time}",
    pipeline: "Пайплайн",
    scope: "Область",
    started: "Начало",
    finished: "Завершение",
    duration: "Длительность",
    steps: "Шаги",
    stepsProgress: "{completed} из {total}",
    stepsProgressShort: "{completed}/{total}",
    stepsFailedCount: "{count} с ошибкой",
    stepsBlockedCount: "{count} заблокировано",
    failedIn: "Ошибка на шаге: {step}",
    runningStep: "Выполняется: {step}",
    completedSuccessfully: "Завершено успешно",
    viewDetails: "Подробнее",
    stepName: "Шаг",
    stepStatus: "Статус",
    stepDuration: "Длительность",
    stepSummary: "Результат",
    attempts: "Попытки",
    attemptNumber: "Попытка {number}",
    errorCode: "Код ошибки",
    errorMessage: "Сообщение об ошибке",
    blockedReason: "Не выполнен из-за ошибки на предыдущем шаге.",
    noSteps: "Нет шагов",
    durationSeconds: "{seconds} сек",
    durationMinutes: "{minutes} мин",
    durationMinutesSeconds: "{minutes} мин {seconds} сек",
    trigger: "Источник",
    triggerSystemd: "systemd",
    triggerManual: "Вручную",
    triggerCli: "CLI",
    stepLabels: {
      inbox_batch: "Обработка входящих",
      task_scoring: "Оценка задач",
      daily_explanation: "Дневное объяснение",
      adaptive_suggestions: "Адаптивные предложения",
      daily_review: "Дневной обзор"
    },
    metricLabels: {
      processed: "Обработано",
      failed: "С ошибкой",
      skipped: "Пропущено",
      scored: "Оценено",
      top_score: "Макс. оценка",
      bottleneck: "Узкое место",
      confidence: "Уверенность",
      adaptations: "Адаптаций",
      tasks: "Задач",
      review_id: "ID обзора",
      mode: "Режим"
    },
    summaryHeadlines: {
      inboxProcessed: "Обработано входящих: {count}",
      tasksScored: "Оценено задач: {count}",
      bottleneckIdentified: "Выявлено узкое место: {value}",
      dailyExplanationGenerated: "Сформировано дневное объяснение",
      suggestionsGenerated: "Сформировано адаптаций: {adaptations}, задач: {tasks}",
      dailyReviewCreated: "Создан дневной обзор",
      dailyReviewUpdated: "Обновлён дневной обзор",
      stepCompleted: "Шаг завершён"
    }
  }
};
