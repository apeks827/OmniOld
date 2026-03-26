#!/usr/bin/env python3
"""Test script to validate enhanced error logging."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from opti.core.logging import (
    get_logger,
    set_correlation_id,
    get_correlation_id,
    log_exception,
)


async def test_correlation_id():
    """Test correlation ID functionality."""
    print("=== Testing Correlation ID ===")
    
    # Test auto-generation
    cid1 = set_correlation_id()
    print(f"Auto-generated correlation ID: {cid1}")
    assert get_correlation_id() == cid1
    
    # Test explicit setting
    cid2 = set_correlation_id("test-correlation-123")
    print(f"Explicit correlation ID: {cid2}")
    assert get_correlation_id() == "test-correlation-123"
    
    print("✓ Correlation ID tests passed\n")


async def test_structured_logging():
    """Test structured logging with exceptions."""
    print("=== Testing Structured Logging ===")
    
    logger = get_logger("test_logger")
    set_correlation_id("test-log-456")
    
    # Test simple exception logging
    try:
        raise ValueError("Test error message")
    except Exception as e:
        log_exception(
            logger,
            e,
            message="Test exception occurred",
            extra_context={"user_id": "test-user", "action": "test-action"}
        )
    
    print("✓ Structured logging test passed\n")


async def test_exception_chain():
    """Test exception chain logging."""
    print("=== Testing Exception Chain ===")
    
    logger = get_logger("test_chain_logger")
    set_correlation_id("test-chain-789")
    
    # Test exception chain
    try:
        try:
            raise ValueError("Root cause error")
        except ValueError as e:
            raise RuntimeError("Intermediate error") from e
    except Exception as e:
        log_exception(
            logger,
            e,
            message="Chained exception occurred",
            extra_context={"operation": "test-chain"}
        )
    
    print("✓ Exception chain test passed\n")


async def test_api_error_simulation():
    """Simulate API error with correlation ID."""
    print("=== Testing API Error Simulation ===")
    
    from opti.core.errors import AppError, NotFoundError, ValidationError
    
    logger = get_logger("test_api_logger")
    set_correlation_id("api-test-001")
    
    # Test AppError
    try:
        raise NotFoundError("Resource not found", details={"resource_id": "123"})
    except AppError as e:
        logger.warning(
            "Application error: %s - %s",
            e.code,
            e.message,
            extra={
                "context": {
                    "details": dict(e.details),
                    "status_code": e.status_code,
                    "correlation_id": get_correlation_id(),
                }
            }
        )
    
    # Test ValidationError
    try:
        raise ValidationError("Invalid input", details={"field": "email"})
    except AppError as e:
        logger.warning(
            "Validation error: %s - %s",
            e.code,
            e.message,
            extra={
                "context": {
                    "details": dict(e.details),
                    "status_code": e.status_code,
                    "correlation_id": get_correlation_id(),
                }
            }
        )
    
    print("✓ API error simulation passed\n")


async def main():
    """Run all tests."""
    print("Starting error logging validation tests...\n")
    
    try:
        await test_correlation_id()
        await test_structured_logging()
        await test_exception_chain()
        await test_api_error_simulation()
        
        print("=" * 50)
        print("✓ All error logging tests passed!")
        print("=" * 50)
        return 0
    except Exception as e:
        print(f"\n✗ Test failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
