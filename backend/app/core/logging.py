"""JSON logging setup for application messages."""

import json
import logging
from datetime import UTC, datetime
from typing import TextIO


class JsonStreamHandler(logging.StreamHandler[TextIO]):
    """Identify the stream handler owned by the application."""


class JsonFormatter(logging.Formatter):
    """Format each log record as one JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str) -> None:
    """Configure an application-owned stream handler without altering root handlers."""
    logger = logging.getLogger("app")
    if not any(isinstance(handler, JsonStreamHandler) for handler in logger.handlers):
        handler = JsonStreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False