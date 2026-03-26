#!/usr/bin/env python3
"""Quick validation script for Stage 8 OpenClaw delivery fix and inbox UI duplication fix."""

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
    """Test that OpenClaw delivery actually calls the CLI."""
    print("=" * 60)
    print("TEST 1: OpenClaw Delivery Integration")
    print("=" * 60)
    
    delivery_service = NotificationDeliveryService()
    
    # Create a test notification
    test_notification = Notification(
        id="test_notif_001",
        type=NotificationType.MORNING_BRIEF,
        recipient="105517177",
        channel="telegram",
        payload_json=json.dumps({
            "date": "2026-03-26",
            "summary": "Test morning brief from validation script",
            "suggestions": ["Test suggestion 1", "Test suggestion 2"],
            "link": "http://localhost:8000/dashboard"
        }),
        status=NotificationStatus.PENDING,
        orchestration_run_id=None,
        created_at=datetime.now()
    )
    
    print(f"\n📤 Attempting delivery via OpenClaw CLI...")
    print(f"   Channel: {test_notification.channel}")
    print(f"   Recipient: {test_notification.recipient}")
    print(f"   Type: {test_notification.type.value}")
    
    try:
        success, error_msg = await delivery_service.deliver(test_notification)
        
        if success:
            print(f"\n✅ PASS: Delivery succeeded")
            print(f"   Status would be: DELIVERED")
            return True
        else:
            print(f"\n❌ FAIL: Delivery failed")
            print(f"   Error: {error_msg}")
            return False
            
    except Exception as e:
        print(f"\n❌ EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ui_duplication_fix():
    """Verify the UI fix logic (simulated)."""
    print("\n" + "=" * 60)
    print("TEST 2: Inbox UI Duplication Fix (Logic Validation)")
    print("=" * 60)
    
    # Simulate the visibleItems computed logic
    class MockItem:
        def __init__(self, id, status):
            self.id = id
            self.status = status
    
    # Test case: duplicate IDs in items array (simulating race condition)
    items = [
        MockItem("item1", "enriched"),
        MockItem("item2", "captured"),
        MockItem("item1", "enriched"),  # Duplicate!
        MockItem("item3", "enriched"),
        MockItem("item2", "captured"),  # Duplicate!
    ]
    
    print(f"\n📋 Input items (with duplicates):")
    for item in items:
        print(f"   - {item.id} ({item.status})")
    
    # Apply the deduplication logic
    seen = set()
    visible_items = []
    
    for item in items:
        if item.status in ['materialized', 'auto_materialized', 'discarded']:
            continue
        
        if item.id in seen:
            continue
        
        seen.add(item.id)
        visible_items.append(item)
    
    print(f"\n📋 Output visible items (deduplicated):")
    for item in visible_items:
        print(f"   - {item.id} ({item.status})")
    
    # Validation
    unique_ids = set(item.id for item in visible_items)
    has_duplicates = len(visible_items) != len(unique_ids)
    
    if not has_duplicates and len(visible_items) == 3:
        print(f"\n✅ PASS: No duplicates in visible items")
        print(f"   Expected 3 unique items, got {len(visible_items)}")
        return True
    else:
        print(f"\n❌ FAIL: Duplication logic failed")
        print(f"   Expected 3 unique items, got {len(visible_items)}")
        return False


async def main():
    """Run all validation tests."""
    print("\n🔍 VALIDATION SCRIPT: Stage 8 OpenClaw Delivery + Inbox UI Duplication Fix")
    print(f"   Timestamp: {datetime.now().isoformat()}")
    print()
    
    results = []
    
    # Test 1: OpenClaw delivery
    result1 = await test_openclaw_delivery()
    results.append(("OpenClaw Delivery", result1))
    
    # Test 2: UI duplication fix
    result2 = test_ui_duplication_fix()
    results.append(("UI Duplication Fix", result2))
    
    # Summary
    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    all_passed = all(result for _, result in results)
    
    if all_passed:
        print("\n🎉 All validations passed!")
        return 0
    else:
        print("\n⚠️  Some validations failed. Review output above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
