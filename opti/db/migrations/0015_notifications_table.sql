-- Migration: Notifications Table
-- Stage 8: Notification Integration & Morning Brief Delivery
-- Purpose: Track notification content, delivery status, and orchestration linkage

CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,                      -- 'morning_brief', 'evening_review', 'midday_replan' (future)
    recipient TEXT NOT NULL,                 -- user identifier (e.g., 'sergey')
    channel TEXT NOT NULL,                   -- 'openclaw', 'email' (future), 'push' (future)
    payload_json TEXT NOT NULL,              -- JSON-encoded notification content
    status TEXT NOT NULL DEFAULT 'pending',  -- 'pending', 'delivered', 'failed'
    orchestration_run_id TEXT,               -- Link to orchestration run that generated this notification
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    delivered_at TEXT,
    error_message TEXT,
    FOREIGN KEY (orchestration_run_id) REFERENCES orchestration_runs(run_id) ON DELETE SET NULL
);

-- Index for recipient + time-based queries (e.g., recent notifications for user)
CREATE INDEX IF NOT EXISTS idx_notifications_recipient_created ON notifications(recipient, created_at DESC);

-- Index for status-based queries (e.g., find pending notifications for delivery)
CREATE INDEX IF NOT EXISTS idx_notifications_status ON notifications(status);

-- Index for orchestration run linkage (e.g., find all notifications from a specific run)
CREATE INDEX IF NOT EXISTS idx_notifications_orchestration_run ON notifications(orchestration_run_id);
