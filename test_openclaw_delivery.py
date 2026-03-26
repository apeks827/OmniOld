#!/usr/bin/env python3
"""Test script for real OpenClaw message delivery."""

import asyncio
import sys
from pathlib import Path

# Add opti to path
sys.path.insert(0, str(Path(__file__).parent))

from opti.domains.notifications.delivery import NotificationDeliveryService
from opti.domains.notifications.models import Notification, NotificationType, NotificationStatus
from datetime import datetime
import json


async def test_openclaw_delivery():
    """Test real OpenClaw message delivery."""
    
    print("=" * 80)
    print("Testing Real OpenClaw Message Delivery")
    print("=" * 80)
    
    # Create a test notification
    test_payload = {
        "type": "morning_brief",
        "date": "2026-03-26",
        "summary": "Test morning brief from Opti notification system",
        "suggestions_count": 3,
        "primary_bottleneck": "time_pressure",
        "link": "/suggestions?date=2026-03-26",
        "suggestions": [
            {"text": "Test suggestion 1: Schedule buffer for deep work"},
            {"text": "Test suggestion 2: Break down large task into subtasks"},
            {"text": "Test suggestion 3: Move high-priority task to calendar"}
        ]
    }
    
    notification = Notification(
        id="test_notif_001",
        type=NotificationType.MORNING_BRIEF,
        recipient="105517177",  # Sergey's Telegram chat ID
        channel="telegram",
        payload_json=json.dumps(test_payload),
        status=NotificationStatus.PENDING,
        orchestration_run_id="test_run_001",
        created_at=datetime.now(),
    )
    
    print(f"\nTest notification created:")
    print(f"  ID: {notification.id}")
    print(f"  Type: {notification.type.value}")
    print(f"  Recipient: {notification.recipient}")
    print(f"  Channel: {notification.channel}")
    print(f"  Status: {notification.status.value}")
    
    # Create delivery service
    delivery_service = NotificationDeliveryService()
    
    print(f"\nAttempting delivery via OpenClaw...")
    print(f"  Target: {notification.recipient}")
    print(f"  Channel: {notification.channel}")
    
    # Attempt delivery
    success, error_message = await delivery_service.deliver(notification)
    
    print(f"\nDelivery result:")
    print(f"  Success: {success}")
    if error_message:
        print(f"  Error: {error_message}")
    else:
        print(f"  Status: Message delivered successfully!")
    
    print("\n" + "=" * 80)
    
    if success:
        print("✅ PASS: Real OpenClaw delivery successful")
        print("\nCheck your Telegram to verify the message was received.")
        return 0
    else:
        print("❌ FAIL: OpenClaw delivery failed")
        print(f"\nError: {error_message}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(test_openclaw_delivery())
    sys.exit(exit_code)
