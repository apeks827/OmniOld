"""Error response schemas for API endpoints."""

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Individual error detail."""
    code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(
        None, description="Optional structured error details"
    )


class ErrorResponse(BaseModel):
    """Standard error response format."""
    error: ErrorDetail = Field(..., description="Error information")


# Convenience functions for creating error responses
def create_error_response(
    code: str,
    message: str,
    details: Optional[Dict[str, Any]] = None,
    status_code: int = 400,
) -> tuple[int, Dict[str, Any]]:
    """Create standardized error response."""
    error_detail = ErrorDetail(
        code=code,
        message=message,
        details=details,
    )
    error_response = ErrorResponse(error=error_detail)
    return status_code, error_response.model_dump(exclude_none=True)


def validation_error(
    message: str,
    details: Optional[Dict[str, Any]] = None,
) -> tuple[int, Dict[str, Any]]:
    """Create validation error response."""
    return create_error_response("validation_error", message, details, 400)


def not_found_error(
    message: str,
    details: Optional[Dict[str, Any]] = None,
) -> tuple[int, Dict[str, Any]]:
    """Create not found error response."""
    return create_error_response("not_found", message, details, 404)


def conflict_error(
    message: str,
    details: Optional[Dict[str, Any]] = None,
) -> tuple[int, Dict[str, Any]]:
    """Create conflict error response."""
    return create_error_response("conflict", message, details, 409)


def internal_error(
    message: str = "Internal server error",
    details: Optional[Dict[str, Any]] = None,
) -> tuple[int, Dict[str, Any]]:
    """Create internal server error response."""
    return create_error_response("internal_server_error", message, details, 500)