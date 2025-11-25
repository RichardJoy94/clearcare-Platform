"""
Structured logging configuration for ClearCare Platform.
"""
import logging
import sys
import json
from datetime import datetime
from typing import Optional, Dict, Any

from fastapi import Request


class JsonFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record):
        log_record = {
            "level": record.levelname,
            "time": self.formatTime(record, "%Y-%m-%d %H:%M:%S"),
            "message": record.getMessage(),
            "name": record.name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        if hasattr(record, 'extra_fields'):
            log_record.update(record.extra_fields)
            
        return json.dumps(log_record)


def configure_logging():
    """Configure structured logging for the application."""
    # Create handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    
    # Configure root logger
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers = [handler]
    
    # Configure specific loggers
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)
    
    # Log configuration
    logging.info("Structured logging configured", extra={"extra_fields": {"component": "logging"}})


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance with the given name."""
    return logging.getLogger(name)


def log_exception(
    logger: logging.Logger,
    message: str,
    *,
    request: Optional[Request] = None,
    extra: Optional[Dict[str, Any]] = None,
    exc: Optional[BaseException] = None,
) -> None:
    """Log an exception with structured context."""
    extra_fields: Dict[str, Any] = dict(extra or {})

    if request is not None:
        try:
            extra_fields.setdefault("path", request.url.path)
        except Exception:
            pass
        extra_fields.setdefault("method", getattr(request, "method", None))
        request_id = request.headers.get("x-request-id") or request.headers.get(
            "X-Request-Id"
        )
        if request_id:
            extra_fields.setdefault("request_id", request_id)

    if exc is not None:
        orig = getattr(exc, "orig", exc)
        pgcode = getattr(orig, "pgcode", None)
        if pgcode:
            extra_fields.setdefault("pgcode", pgcode)
        diag = getattr(orig, "diag", None)
        if diag is not None:
            for attr in ("message_primary", "detail", "hint"):
                value = getattr(diag, attr, None)
                if value:
                    extra_fields.setdefault(f"pg_{attr}", value)

    logger.exception(message, exc_info=exc, extra={"extra_fields": extra_fields})
