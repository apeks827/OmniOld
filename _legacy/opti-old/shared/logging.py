"""Structured logging setup for Opti."""
import logging
import sys
from typing import Any

# Simple structured logging using standard library
# Can be upgraded to structlog later if needed


def setup_logging(level: str = "INFO") -> None:
    """Configure application logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance."""
    return logging.getLogger(name)


class StructuredLogger:
    """Wrapper for structured logging with context."""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
    
    def _log(self, level: int, message: str, **context: Any) -> None:
        """Log with structured context."""
        if context:
            extra_info = " | ".join(f"{k}={v}" for k, v in context.items())
            message = f"{message} | {extra_info}"
        self.logger.log(level, message)
    
    def debug(self, message: str, **context: Any) -> None:
        """Log debug message."""
        self._log(logging.DEBUG, message, **context)
    
    def info(self, message: str, **context: Any) -> None:
        """Log info message."""
        self._log(logging.INFO, message, **context)
    
    def warning(self, message: str, **context: Any) -> None:
        """Log warning message."""
        self._log(logging.WARNING, message, **context)
    
    def error(self, message: str, **context: Any) -> None:
        """Log error message."""
        self._log(logging.ERROR, message, **context)
    
    def critical(self, message: str, **context: Any) -> None:
        """Log critical message."""
        self._log(logging.CRITICAL, message, **context)
