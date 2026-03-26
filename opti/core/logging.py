"""Application logging configuration."""

from __future__ import annotations

import json
import logging
import sys
import uuid
from contextvars import ContextVar
from typing import Any

from opti.core.config import settings

# Context variable for request-scoped correlation IDs.
correlation_id_var: ContextVar[str | None] = ContextVar("correlation_id", default=None)


class StructuredFormatter(logging.Formatter):
    """Formatter that enriches log lines with structured context."""

    def format(self, record: logging.LogRecord) -> str:
        record.correlation_id = correlation_id_var.get() or "-"
        message = super().format(record)

        structured_parts: list[str] = []

        context = getattr(record, "context", None)
        if context:
            structured_parts.append(f"context={json.dumps(context, default=str, ensure_ascii=False)}")

        if record.exc_info:
            exception_chain = self._format_exception_chain(record.exc_info[1])
            if exception_chain:
                structured_parts.append(
                    f"exception_chain={json.dumps(exception_chain, ensure_ascii=False)}"
                )

        if structured_parts:
            return f"{message} | {' | '.join(structured_parts)}"
        return message

    def _format_exception_chain(self, exc: BaseException | None) -> list[str]:
        chain_parts: list[str] = []
        current_exc = exc
        while current_exc is not None:
            chain_parts.append(f"{type(current_exc).__name__}: {current_exc}")
            current_exc = current_exc.__cause__ or current_exc.__context__
        return chain_parts if len(chain_parts) > 1 else []


def configure_logging() -> None:
    """Configure application logging."""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG if settings.debug else logging.INFO)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG if settings.debug else logging.INFO)
    console_handler.setFormatter(
        StructuredFormatter(
            "%(asctime)s - %(correlation_id)s - %(name)s - %(levelname)s - %(message)s"
        )
    )

    root_logger.addHandler(console_handler)


def get_logger(name: str) -> logging.Logger:
    """Get a named logger."""
    return logging.getLogger(name)


def set_correlation_id(correlation_id: str | None = None) -> str:
    """Set the correlation ID for the current async context."""
    resolved_id = correlation_id or str(uuid.uuid4())
    correlation_id_var.set(resolved_id)
    return resolved_id


def clear_correlation_id() -> None:
    """Clear the correlation ID for the current async context."""
    correlation_id_var.set(None)


def get_correlation_id() -> str | None:
    """Get the current correlation ID."""
    return correlation_id_var.get()


def log_exception(
    logger: logging.Logger,
    exc: BaseException,
    message: str = "Exception occurred",
    level: int = logging.ERROR,
    extra_context: dict[str, Any] | None = None,
) -> None:
    """Log an exception with traceback, correlation ID, and structured context."""
    context: dict[str, Any] = {
        "exception_type": type(exc).__name__,
        "exception_message": str(exc),
        "correlation_id": get_correlation_id(),
    }

    if extra_context:
        context.update(extra_context)

    chain: list[str] = []
    current: BaseException | None = exc
    while current is not None:
        chain.append(f"{type(current).__name__}: {current}")
        current = current.__cause__ or current.__context__

    if len(chain) > 1:
        context["exception_chain"] = chain

    logger.log(
        level,
        f"{message}: {exc}",
        exc_info=(type(exc), exc, exc.__traceback__),
        extra={"context": context},
    )


configure_logging()
