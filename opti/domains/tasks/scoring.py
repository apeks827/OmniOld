"""Task importance/context scoring for calendar suggestions."""

from datetime import datetime, timedelta
from typing import Optional

from opti.domains.tasks.models import Task, TaskPriority, TaskStatus


def calculate_scheduling_score(task: Task, now: Optional[datetime] = None) -> int:
    """
    Calculate composite scheduling score for a task.
    
    Score combines:
    - Base priority (user intent)
    - Urgency boost (due date proximity)
    - Recency penalty (task age)
    
    Args:
        task: Task to score
        now: Current time (defaults to datetime.now())
    
    Returns:
        int: Score 0-100 (higher = schedule sooner)
        
    Notes:
        - Only pending tasks get non-zero scores
        - Completed/cancelled tasks return 0
        - Score is deterministic and computed on-demand
    """
    if task.status != TaskStatus.PENDING:
        return 0  # Only score pending tasks
    
    now = now or datetime.now()
    
    # Base priority score
    base = _base_priority_score(task.priority)
    
    # Urgency boost from due date
    urgency = _urgency_boost(task.due_date, now)
    
    # Recency penalty for stale tasks
    recency = _recency_penalty(task.created_at, now)
    
    # Clamp to 0-100
    score = max(0, min(100, base + urgency + recency))
    
    return score


def _base_priority_score(priority: TaskPriority) -> int:
    """Map user priority to base score."""
    mapping = {
        TaskPriority.URGENT: 70,
        TaskPriority.HIGH: 50,
        TaskPriority.MEDIUM: 30,
        TaskPriority.LOW: 10,
    }
    return mapping.get(priority, 30)


def _urgency_boost(due_date: Optional[datetime], now: datetime) -> int:
    """Calculate urgency boost based on due date proximity."""
    if not due_date:
        return 0
    
    delta = due_date - now
    
    if delta.total_seconds() < 0:
        return 25  # Overdue (was 30, reduced to smooth cliff with <6h)
    elif delta < timedelta(hours=6):
        return 25  # Due in <6 hours (was 20 for <24h)
    elif delta < timedelta(hours=24):
        return 20  # Due in 6-24 hours
    elif delta < timedelta(days=3):
        return 10  # 1-3 days
    elif delta < timedelta(days=7):
        return 5   # 4-7 days
    else:
        return 0   # > 7 days


def _recency_penalty(created_at: datetime, now: datetime) -> int:
    """Penalize tasks that have been pending for a long time."""
    # Handle null case as defensive programming
    if not created_at:
        return 0
    
    age = now - created_at
    
    if age < timedelta(days=3):
        return 0
    elif age < timedelta(days=7):
        return -5
    elif age < timedelta(days=14):
        return -10
    else:
        return -10  # Reduced from -15 to avoid zeroing out old tasks completely
