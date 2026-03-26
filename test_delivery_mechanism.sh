#!/bin/bash

echo "Testing OpenClaw delivery mechanisms..."

echo ""
echo "=== Test 1: Valid delivery ==="
echo "Running: openclaw message send --channel telegram --target 105517177 --message 'Test successful delivery' --json"
result=$(openclaw message send --channel telegram --target 105517177 --message "Test successful delivery" --json 2>&1)
exit_code=$?
echo "Exit code: $exit_code"
echo "Output: $result"
echo ""

if [ $exit_code -eq 0 ]; then
    echo "✅ SUCCESS: Delivery command returned exit code 0"
    if echo "$result" | grep -q "messageId"; then
        echo "✅ SUCCESS: Response contains messageId field"
    else
        echo "⚠️  WARNING: Response doesn't contain messageId field"
    fi
else
    echo "❌ FAILURE: Delivery command failed with exit code $exit_code"
fi

echo ""
echo "=== Test 2: Invalid target (should fail) ==="
echo "Running: openclaw message send --channel telegram --target invalid_target --message 'Test failed delivery' --json"
result=$(openclaw message send --channel telegram --target invalid_target --message "Test failed delivery" --json 2>&1)
exit_code=$?
echo "Exit code: $exit_code"
echo "Output: $result"
echo ""

if [ $exit_code -ne 0 ]; then
    echo "✅ SUCCESS: Invalid target correctly returned non-zero exit code"
else
    echo "❌ FAILURE: Invalid target should have failed but returned exit code 0"
fi

echo ""
echo "=== Test 3: Verify which openclaw works ==="
result=$(which openclaw)
echo "OpenClaw binary location: $result"

if [ -n "$result" ] && [ -f "$result" ]; then
    echo "✅ SUCCESS: OpenClaw binary exists and is accessible"
else
    echo "❌ FAILURE: OpenClaw binary not found"
fi

echo ""
echo "All tests completed!"