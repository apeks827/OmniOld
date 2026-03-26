#!/bin/bash
# Final QA verification for all fixes using browser automation
# Tests all fixes A, B, C, D together

set -e

BASE_URL="http://localhost:5173"
API_URL="http://localhost:8000"

echo "=========================================="
echo "FINAL QA: All Fixes Combined Verification"
echo "=========================================="
echo ""

# Test item ID (the fresh one we saw)
TEST_ITEM_ID="7bdbe74c-b61a-4ab3-bd19-0ec36dadb681"

echo "Test Setup:"
echo "  - Frontend: $BASE_URL"
echo "  - Backend: $API_URL"
echo "  - Test Item: $TEST_ITEM_ID"
echo ""

# Verify services are running
echo "1. Verifying services..."
if ! curl -s "$API_URL/health" > /dev/null; then
    echo "❌ Backend not responding"
    exit 1
fi

if ! curl -s "$BASE_URL" > /dev/null; then
    echo "❌ Frontend not responding"
    exit 1
fi

echo "✅ Services running"
echo ""

# Open browser and navigate to tasks page
echo "2. Opening browser to Tasks page..."
agent-browser open "$BASE_URL/tasks"
sleep 2

echo "3. Taking initial snapshot..."
agent-browser snapshot -i > /tmp/qa_snapshot_initial.txt

# Check if inbox is visible
if grep -q "Inbox" /tmp/qa_snapshot_initial.txt; then
    echo "✅ Inbox section found"
else
    echo "❌ Inbox section not found"
    agent-browser close
    exit 1
fi

echo ""
echo "4. Testing Fix B & C: Re-enrich button visibility and no duplication..."

# Count initial items
INITIAL_COUNT=$(curl -s "$API_URL/api/v1/inbox" | jq '.items | length')
echo "   Initial inbox item count: $INITIAL_COUNT"

# Take snapshot before re-enrich
agent-browser snapshot -i > /tmp/qa_snapshot_before_reenrich.txt

# Find and click re-enrich button for our test item
echo "   Looking for re-enrich button..."
if grep -i "re-enrich\|Re-enrich" /tmp/qa_snapshot_before_reenrich.txt | head -5; then
    echo "✅ Re-enrich button found in UI"
else
    echo "⚠️  Re-enrich button not clearly visible in snapshot"
fi

# Trigger re-enrich via API (simulating button click)
echo ""
echo "   Triggering re-enrich via API..."
REENRICH_RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$API_URL/api/v1/inbox/$TEST_ITEM_ID/force-enrich")
REENRICH_STATUS=$(echo "$REENRICH_RESPONSE" | tail -1)

if [ "$REENRICH_STATUS" = "202" ]; then
    echo "✅ Re-enrich accepted (HTTP 202)"
else
    echo "❌ Re-enrich failed (HTTP $REENRICH_STATUS)"
    echo "$REENRICH_RESPONSE"
fi

# Wait for processing
echo "   Waiting for enrichment processing..."
sleep 3

# Refresh page
echo "   Refreshing page..."
agent-browser reload
sleep 2

# Take snapshot after re-enrich
agent-browser snapshot -i > /tmp/qa_snapshot_after_reenrich.txt

# Count items after re-enrich
AFTER_COUNT=$(curl -s "$API_URL/api/v1/inbox" | jq '.items | length')
echo "   After re-enrich item count: $AFTER_COUNT"

# Check for duplication
if [ "$INITIAL_COUNT" -eq "$AFTER_COUNT" ]; then
    echo "✅ Fix B PASS: No item duplication (count unchanged: $AFTER_COUNT)"
else
    echo "❌ Fix B FAIL: Item count changed from $INITIAL_COUNT to $AFTER_COUNT"
fi

# Check button still visible
if grep -i "re-enrich\|Re-enrich" /tmp/qa_snapshot_after_reenrich.txt | head -5; then
    echo "✅ Fix C PASS: Re-enrich button still visible after operation"
else
    echo "❌ Fix C FAIL: Re-enrich button disappeared"
fi

echo ""
echo "5. Testing Fix C: Multiple re-enrich attempts..."

# Try second re-enrich
echo "   Attempting second re-enrich..."
REENRICH2_RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$API_URL/api/v1/inbox/$TEST_ITEM_ID/force-enrich")
REENRICH2_STATUS=$(echo "$REENRICH2_RESPONSE" | tail -1)

if [ "$REENRICH2_STATUS" = "202" ] || [ "$REENRICH2_STATUS" = "400" ]; then
    echo "✅ Fix C PASS: Multiple re-enrich handled correctly (HTTP $REENRICH2_STATUS)"
else
    echo "❌ Fix C FAIL: Unexpected status (HTTP $REENRICH2_STATUS)"
fi

sleep 2

# Try third re-enrich
echo "   Attempting third re-enrich..."
REENRICH3_RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$API_URL/api/v1/inbox/$TEST_ITEM_ID/force-enrich")
REENRICH3_STATUS=$(echo "$REENRICH3_RESPONSE" | tail -1)

if [ "$REENRICH3_STATUS" = "202" ] || [ "$REENRICH3_STATUS" = "400" ]; then
    echo "✅ Fix C PASS: Third re-enrich handled correctly (HTTP $REENRICH3_STATUS)"
else
    echo "❌ Fix C FAIL: Unexpected status (HTTP $REENRICH3_STATUS)"
fi

echo ""
echo "6. Testing Fix D: No premature LLM unavailability..."

# Check item status
ITEM_STATUS=$(curl -s "$API_URL/api/v1/inbox/$TEST_ITEM_ID" | jq -r '.status')
echo "   Current item status: $ITEM_STATUS"

if [ "$ITEM_STATUS" = "enriched" ] || [ "$ITEM_STATUS" = "enriching" ]; then
    echo "✅ Fix D PASS: Item status is valid ($ITEM_STATUS), no false 'failed' status"
elif [ "$ITEM_STATUS" = "failed" ]; then
    echo "⚠️  Fix D: Item is 'failed' - checking if this is legitimate..."
    # Check if there's actual LLM error
    ITEM_DRAFT=$(curl -s "$API_URL/api/v1/inbox/$TEST_ITEM_ID" | jq -r '.task_draft_json')
    if [ "$ITEM_DRAFT" = "null" ] || [ -z "$ITEM_DRAFT" ]; then
        echo "❌ Fix D FAIL: Item marked failed but no draft (possible false LLM unavailability)"
    else
        echo "✅ Fix D PASS: Item failed but has draft (legitimate failure)"
    fi
else
    echo "⚠️  Fix D: Unexpected status: $ITEM_STATUS"
fi

echo ""
echo "7. Testing Fix A: Stage 8 OpenClaw delivery..."

# Test orchestration trigger (which should use OpenClaw delivery)
echo "   Testing orchestration notification delivery..."

# Check if there are any recent notifications
RECENT_NOTIF=$(curl -s "$API_URL/api/v1/notifications?limit=1" | jq -r '.notifications[0].id // "none"')

if [ "$RECENT_NOTIF" != "none" ]; then
    echo "   Found recent notification: $RECENT_NOTIF"
    NOTIF_STATUS=$(curl -s "$API_URL/api/v1/notifications?limit=1" | jq -r '.notifications[0].status')
    echo "   Notification status: $NOTIF_STATUS"
    
    if [ "$NOTIF_STATUS" = "delivered" ]; then
        echo "✅ Fix A PASS: Notification delivered (OpenClaw delivery working)"
    elif [ "$NOTIF_STATUS" = "pending" ]; then
        echo "⚠️  Fix A: Notification pending (delivery not yet attempted)"
    else
        echo "❌ Fix A FAIL: Notification status is $NOTIF_STATUS"
    fi
else
    echo "⚠️  Fix A: No recent notifications found (orchestration may not have run)"
    echo "   Testing direct OpenClaw CLI..."
    
    # Test OpenClaw CLI directly
    if command -v openclaw &> /dev/null; then
        TEST_MSG="QA Final Verification: OpenClaw delivery test at $(date +%H:%M:%S)"
        OPENCLAW_RESULT=$(openclaw message send --channel telegram --target 105517177 --message "$TEST_MSG" --json 2>&1 || echo "FAILED")
        
        if echo "$OPENCLAW_RESULT" | grep -q "messageId"; then
            echo "✅ Fix A PASS: OpenClaw CLI delivery successful"
        else
            echo "❌ Fix A FAIL: OpenClaw CLI delivery failed"
            echo "   Output: $OPENCLAW_RESULT"
        fi
    else
        echo "❌ Fix A: openclaw command not found"
    fi
fi

echo ""
echo "8. Final visual check..."
agent-browser snapshot -i > /tmp/qa_snapshot_final.txt

# Count visible inbox items in UI
UI_ITEM_COUNT=$(grep -c "inbox.*item\|enriched\|captured" /tmp/qa_snapshot_final.txt || echo "0")
echo "   UI shows approximately $UI_ITEM_COUNT inbox-related elements"

# Close browser
echo ""
echo "9. Cleaning up..."
agent-browser close

echo ""
echo "=========================================="
echo "FINAL QA SUMMARY"
echo "=========================================="
echo ""
echo "Fix A (Stage 8 OpenClaw delivery): Check output above"
echo "Fix B (No visual duplication): Check count comparison above"
echo "Fix C (Button visibility): Check button presence after re-enrich"
echo "Fix D (No false LLM unavailability): Check status validity above"
echo ""
echo "Review the output above for detailed results."
echo ""
echo "Snapshot files saved:"
echo "  - /tmp/qa_snapshot_initial.txt"
echo "  - /tmp/qa_snapshot_before_reenrich.txt"
echo "  - /tmp/qa_snapshot_after_reenrich.txt"
echo "  - /tmp/qa_snapshot_final.txt"
echo ""
