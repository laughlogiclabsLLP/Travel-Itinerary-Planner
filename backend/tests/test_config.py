"""Settings and logging tests."""

import json
import logging
from pathlib import Path

from app.core.config import Settings
from app.core.logging import JsonFormatter, JsonStreamHandler, configure_logging


def test_environment_overrides_defaults(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("TIP_APP_NAME", "Environment wins")
    monkeypatch.setenv("TIP_DATABASE_URL", "sqlite:///override.sqlite3")
    monkeypatch.setenv("TIP_CORS_ORIGINS", '["https://client.example"]')
    env_file = tmp_path / ".env"
    env_file.write_text("TIP_APP_NAME=From file\nTIP_LOG_LEVEL=DEBUG\n", encoding="utf-8")
    settings = Settings(_env_file=env_file)  # type: ignore[call-arg]
    assert settings.app_name == "Environment wins"
    assert settings.database_url == "sqlite:///override.sqlite3"
    assert settings.log_level == "DEBUG"
    assert settings.cors_origins == ["https://client.example"]


def test_json_formatter() -> None:
    record = logging.LogRecord("app.test", logging.INFO, __file__, 1, "hello %s", ("world",), None)
    payload = json.loads(JsonFormatter().format(record))
    assert payload["message"] == "hello world"
    assert payload["level"] == "INFO"
    assert payload["logger"] == "app.test"


def test_logging_setup_is_idempotent() -> None:
    configure_logging("INFO")
    configure_logging("DEBUG")
    logger = logging.getLogger("app")
    assert sum(isinstance(h, JsonStreamHandler) for h in logger.handlers) == 1
    assert logger.level == logging.DEBUG