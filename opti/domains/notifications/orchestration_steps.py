"""Orchestration steps for notification integration (Stage 8)."""

import json
import logging
from datetime import datetime
from typing import Dict, Any, Callable, Awaitable

import aiosqlite

from opti.domains.notifications.repository import NotificationRepository
from opti.domains.notifications.service import NotificationService
from opti.domains.notifications.delivery import NotificationDeliveryService
from opti.domains.notifications.models import NotificationType
from opti.domains.settings.repository import SettingsRepository
from opti.domains.suggestions.repository import SuggestionsRepository

logger = logging.getLogger(__name__)

StepFunction = Callable[[str, str, Dict[str, Any]], Awaitable[Dict[str, Any]]]


def _get_date_str_from_scope(scope_key: str) -> str:
    """Extract date string from scope key (e.g., 'day:2026-03-26' -> '2026-03-26')."""
    if ":" in scope_key:
        return scope_key.split(":", 1)[1]
    return scope_key


async def morning_brief_build_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the morning_brief_build orchestration step.
    
    Assembles morning brief content from daily review and creates notification record.
    
    Output: {step, notification_id, recipient, channel, content_length}
    """
    notification_repo = NotificationRepository(connection)
    settings_repo = SettingsRepository(connection)
    suggestions_repo = SuggestionsRepository(connection)
    notification_service = NotificationService(notification_repo, settings_repo)

    async def morning_brief_build(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Build morning brief notification from orchestration context."""
        try:
            date_str = context.get("date_str") or _get_date_str_from_scope(scope_key)
            
            # Get daily review for today
            daily_review = await suggestions_repo.get_daily_review_by_date(date_str)
            
            if not daily_review:
                logger.warning(f"No daily review found for {date_str}, skipping morning brief")
                return {
                    "step": "morning_brief_build",
                    "skipped": True,
                    "reason": "no_daily_review",
                }
            
            # Get adaptive suggestions count from context
            adaptive_suggestions_data = context.get("adaptive_suggestions", {})
            adaptation_count = adaptive_suggestions_data.get("adaptation_candidates_count", 0)
            task_count = adaptive_suggestions_data.get("task_candidates_count", 0)
            
            # Build morning brief payload
            payload = {
                "type": "morning_brief",
                "date": date_str,
                "summary": daily_review.summary_text,
                "suggestions_count": adaptation_count + task_count,
                "primary_bottleneck": daily_review.primary_bottleneck.value,
                "link": f"/suggestions?date={date_str}",
                "orchestration_run_id": run_id,
            }
            
            # Add top suggestions if available
            if "proposal_summaries" in adaptive_suggestions_data:
                payload["suggestions"] = [
                    {"text": text}
                    for text in adaptive_suggestions_data["proposal_summaries"][:3]
                ]
            
            delivery_channel, delivery_recipient = await notification_service.get_delivery_target()

            # Create notification record
            notification = await notification_service.create_notification(
                notification_type=NotificationType.MORNING_BRIEF,
                recipient=delivery_recipient,
                channel=delivery_channel,
                payload=payload,
                orchestration_run_id=run_id
            )
            
            logger.info(f"Morning brief notification created: {notification.id}")
            
            return {
                "step": "morning_brief_build",
                "notification_id": notification.id,
                "recipient": notification.recipient,
                "channel": notification.channel,
                "content_length": len(notification.payload_json),
            }
            
        except Exception as e:
            logger.error(f"morning_brief_build failed: {e}", exc_info=True)
            return {
                "step": "morning_brief_build",
                "error": str(e),
                "failed": True,
            }

    return morning_brief_build


async def notification_delivery_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the notification_delivery orchestration step.
    
    Delivers pending notification via OpenClaw or fallback mechanism.
    
    Output: {step, notification_id, status, delivered_at}
    """
    notification_repo = NotificationRepository(connection)
    settings_repo = SettingsRepository(connection)
    notification_service = NotificationService(notification_repo, settings_repo)
    delivery_service = NotificationDeliveryService()

    async def notification_delivery(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Deliver notification created by morning_brief_build step."""
        try:
            # Check if notifications are enabled
            notifications_enabled = await notification_service.are_notifications_enabled()
            
            if not notifications_enabled:
                logger.info("Notifications disabled in settings, skipping delivery")
                return {
                    "step": "notification_delivery",
                    "skipped": True,
                    "reason": "notifications_disabled",
                }
            
            # Get notification ID from morning_brief_build step output
            morning_brief_data = context.get("morning_brief_build", {})
            notification_id = morning_brief_data.get("notification_id")
            
            if not notification_id:
                logger.warning("No notification_id in context, skipping delivery")
                return {
                    "step": "notification_delivery",
                    "skipped": True,
                    "reason": "no_notification_id",
                }
            
            # Get notification record
            notification = await notification_service.get_notification(notification_id)
            
            if not notification:
                logger.error(f"Notification {notification_id} not found")
                return {
                    "step": "notification_delivery",
                    "error": "notification_not_found",
                    "failed": True,
                }
            
            # Attempt delivery
            success, error_message = await delivery_service.deliver(notification)
            
            if success:
                # Mark as delivered
                delivered_at = datetime.now()
                await notification_service.mark_delivered(notification_id, delivered_at)
                
                logger.info(f"Notification {notification_id} delivered successfully")
                
                return {
                    "step": "notification_delivery",
                    "notification_id": notification_id,
                    "status": "delivered",
                    "delivered_at": delivered_at.isoformat(),
                }
            else:
                # Mark as failed
                await notification_service.mark_failed(notification_id, error_message or "Unknown error")
                
                logger.error(f"Notification {notification_id} delivery failed: {error_message}")
                
                return {
                    "step": "notification_delivery",
                    "notification_id": notification_id,
                    "status": "failed",
                    "error_message": error_message,
                }
            
        except Exception as e:
            logger.error(f"notification_delivery failed: {e}", exc_info=True)
            return {
                "step": "notification_delivery",
                "error": str(e),
                "failed": True,
            }

    return notification_delivery
