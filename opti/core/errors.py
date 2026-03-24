"""Shared application and domain error classes."""

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass
class AppError(Exception):
    """Base application error."""
    code: str
    message: str
    status_code: int = 400
    details: Mapping[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return f"{self.code}: {self.message}"


class NotFoundError(AppError):
    """Resource not found error."""
    def __init__(self, message: str, details: Mapping[str, Any] = None) -> None:
        super().__init__(
            code="not_found",
            message=message,
            status_code=404,
            details=details or {}
        )


class ValidationError(AppError):
    """Validation error."""
    def __init__(self, message: str, details: Mapping[str, Any] = None) -> None:
        super().__init__(
            code="validation_error",
            message=message,
            status_code=400,
            details=details or {}
        )


class ConflictError(AppError):
    """Business rule violation error."""
    def __init__(self, message: str, details: Mapping[str, Any] = None) -> None:
        super().__init__(
            code="conflict",
            message=message,
            status_code=409,
            details=details or {}
        )


class DatabaseError(AppError):
    """Database operation error."""
    def __init__(self, message: str, details: Mapping[str, Any] = None) -> None:
        super().__init__(
            code="database_error",
            message=message,
            status_code=500,
            details=details or {}
        )


class InternalServerError(AppError):
    """Unexpected server error."""
    def __init__(self, message: str = "Internal server error", details: Mapping[str, Any] = None) -> None:
        super().__init__(
            code="internal_server_error",
            message=message,
            status_code=500,
            details=details or {}
        )


class MigrationError(AppError):
    """Database migration error."""
    def __init__(self, message: str, details: Mapping[str, Any] = None) -> None:
        super().__init__(
            code="migration_error",
            message=message,
            status_code=500,
            details=details or {}
        )



def error_to_dict(error: AppError) -> dict[str, Any]:
    """Convert AppError to JSON-serializable dict."""
    return {
        "code": error.code,
        "message": error.message,
        "details": dict(error.details),
    }