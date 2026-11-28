"""Structured JSON logging configuration."""

import datetime
import json
import logging
import sys
import traceback
from typing import Any


class JSONFormatter(logging.Formatter):
    """Emit structured JSON log lines for key operations."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict[str, Any] = {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Include tenant_id and document_id if present
        if hasattr(record, "tenant_id"):
            log_entry["tenant_id"] = record.tenant_id
        if hasattr(record, "document_id"):
            log_entry["document_id"] = record.document_id

        # Include exception info
        if record.exc_info and record.exc_info[0] is not None:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": "".join(traceback.format_exception(*record.exc_info)),
            }

        # Include extra fields (any key not in the standard set)
        standard_keys = {
            "name", "msg", "args", "created", "relativeCreated",
            "exc_info", "exc_text", "filename", "funcName", "generated",
            "levelname", "levelno", "lineno", "module", "msecs", "message",
            "pathname", "process", "processName", "stack_info", "thread",
            "threadName", "taskName", "tenant_id", "document_id",
        }
        for key, value in record.__dict__.items():
            if key not in standard_keys:
                log_entry[key] = value

        return json.dumps(log_entry, default=str)


def setup_logging(level: int = logging.INFO) -> None:
    """Configure root logger with JSON formatting."""
    root = logging.getLogger()
    root.setLevel(level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    root.addHandler(handler)

    # Reduce noise from heavy dependencies
    for noisy in ("transformers", "torch", "huggingface", "httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
