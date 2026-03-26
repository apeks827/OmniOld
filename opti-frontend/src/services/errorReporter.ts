interface ErrorReport {
  error_type: string
  message: string
  level?: 'ERROR' | 'WARNING' | 'CRITICAL'
  context?: Record<string, unknown>
  stack_trace?: string
  correlation_id?: string
  user_id?: string
  session_id?: string
  timestamp?: string
}

class ErrorReporter {
  private batch: ErrorReport[] = []
  private recentActions: Array<{ action: string; timestamp: string; meta?: Record<string, unknown> }> = []
  private readonly maxBatchSize = 10
  private readonly maxStoredActions = 20
  private readonly flushInterval = 5000
  private flushTimer: number | null = null
  private isOnline = typeof navigator !== 'undefined' ? navigator.onLine : true

  constructor() {
    if (typeof window !== 'undefined') {
      window.addEventListener('online', () => {
        this.isOnline = true
        void this.flush()
      })
      window.addEventListener('offline', () => {
        this.isOnline = false
      })
      window.addEventListener('error', (event) => {
        const target = event.target as HTMLElement | null
        if (target && target !== window.document.documentElement) {
          this.trackAction('window-error', {
            target: target.tagName,
            source: 'window'
          })
        }
      }, true)
    }
  }

  trackAction(action: string, meta?: Record<string, unknown>): void {
    this.recentActions.push({
      action,
      timestamp: new Date().toISOString(),
      meta,
    })

    if (this.recentActions.length > this.maxStoredActions) {
      this.recentActions.shift()
    }
  }

  setLastCorrelationId(correlationId?: string): void {
    if (!correlationId || typeof localStorage === 'undefined') {
      return
    }
    localStorage.setItem('last-correlation-id', correlationId)
  }

  getLastCorrelationId(): string | undefined {
    if (typeof localStorage === 'undefined') {
      return undefined
    }
    return localStorage.getItem('last-correlation-id') || undefined
  }

  async report(
    errorType: string,
    message: string,
    options: {
      level?: 'ERROR' | 'WARNING' | 'CRITICAL'
      context?: Record<string, unknown>
      stackTrace?: string
      correlationId?: string
      userId?: string
      sessionId?: string
    } = {}
  ): Promise<void> {
    const report: ErrorReport = {
      error_type: errorType,
      message,
      level: options.level || 'ERROR',
      context: this.enrichContext(options.context),
      stack_trace: options.stackTrace,
      correlation_id: options.correlationId || this.getLastCorrelationId(),
      user_id: options.userId,
      session_id: options.sessionId,
      timestamp: new Date().toISOString(),
    }

    this.batch.push(report)

    if (this.batch.length >= this.maxBatchSize || options.level === 'CRITICAL') {
      await this.flush()
    } else {
      this.scheduleFlush()
    }
  }

  async reportError(
    error: Error,
    options: {
      level?: 'ERROR' | 'WARNING' | 'CRITICAL'
      context?: Record<string, unknown>
      correlationId?: string
      userId?: string
      sessionId?: string
    } = {}
  ): Promise<void> {
    await this.report(error.name || 'Error', error.message, {
      ...options,
      stackTrace: error.stack,
    })
  }

  async reportUnknownError(
    error: unknown,
    options: {
      level?: 'ERROR' | 'WARNING' | 'CRITICAL'
      context?: Record<string, unknown>
      correlationId?: string
      userId?: string
      sessionId?: string
    } = {}
  ): Promise<void> {
    if (error instanceof Error) {
      await this.reportError(error, options)
      return
    }

    await this.report('UnknownError', String(error), options)
  }

  async reportVueError(
    error: unknown,
    component: string,
    info: string,
    options: {
      correlationId?: string
      userId?: string
      sessionId?: string
    } = {}
  ): Promise<void> {
    const normalized = error instanceof Error ? error : new Error(String(error))
    await this.reportError(normalized, {
      level: 'ERROR',
      context: {
        component,
        info,
        component_stack: info,
      },
      ...options,
    })
  }

  async reportApiError(
    errorCode: string,
    message: string,
    options: {
      correlationId?: string
      url?: string
      method?: string
      statusCode?: number
      userId?: string
      sessionId?: string
      details?: Record<string, unknown>
    } = {}
  ): Promise<void> {
    await this.report(errorCode, message, {
      level: 'ERROR',
      context: {
        url: options.url,
        method: options.method,
        status_code: options.statusCode,
        ...(options.details || {}),
      },
      correlationId: options.correlationId,
      userId: options.userId,
      sessionId: options.sessionId,
    })
  }

  private enrichContext(context?: Record<string, unknown>): Record<string, unknown> {
    const route = typeof window !== 'undefined' ? window.location.pathname + window.location.search : undefined
    const userAgent = typeof navigator !== 'undefined' ? navigator.userAgent : undefined

    return {
      ...(context || {}),
      user_agent: userAgent,
      route,
      recent_actions: [...this.recentActions],
      page_url: typeof window !== 'undefined' ? window.location.href : undefined,
      timestamp: new Date().toISOString(),
    }
  }

  private scheduleFlush(): void {
    if (this.flushTimer !== null || typeof window === 'undefined') {
      return
    }

    this.flushTimer = window.setTimeout(() => {
      void this.flush()
    }, this.flushInterval)
  }

  private getEndpointUrl(path: string): string {
    const base = (import.meta as any).env.VITE_API_BASE_URL ?? '/'
    if (base.endsWith('/')) {
      return `${base.replace(/\/$/, '')}${path}`
    }
    return `${base}${path}`
  }

  async flush(): Promise<void> {
    if (this.flushTimer !== null) {
      clearTimeout(this.flushTimer)
      this.flushTimer = null
    }

    if (this.batch.length === 0 || !this.isOnline) {
      return
    }

    const errorsToSend = [...this.batch]
    this.batch = []

    try {
      const isSingle = errorsToSend.length === 1
      const url = this.getEndpointUrl(isSingle ? '/api/v1/errors/frontend' : '/api/v1/errors/frontend/bulk')
      const body = isSingle ? errorsToSend[0] : { errors: errorsToSend }

      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(body),
        credentials: 'include',
      })

      const correlationId = response.headers.get('x-correlation-id') || undefined
      this.setLastCorrelationId(correlationId)

      if (!response.ok) {
        throw new Error(`Error reporter HTTP ${response.status}`)
      }
    } catch (err) {
      console.error('[ErrorReporter] Failed to send errors:', err)
      this.batch.unshift(...errorsToSend)
      if (this.batch.length > 100) {
        this.batch = this.batch.slice(0, 100)
      }
    }
  }

  getBatchSize(): number {
    return this.batch.length
  }

  clearBatch(): void {
    this.batch = []
    if (this.flushTimer !== null) {
      clearTimeout(this.flushTimer)
      this.flushTimer = null
    }
  }
}

export const errorReporter = new ErrorReporter()
export { ErrorReporter }
