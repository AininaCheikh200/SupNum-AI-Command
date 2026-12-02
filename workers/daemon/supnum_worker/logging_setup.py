"""Logging setup with secret redaction and size-bounded file rotation."""

from __future__ import annotations

import logging
import logging.handlers
import os
import sys
from pathlib import Path
from typing import Optional

from .redaction import SecretRedactor, get_default_redactor

_CONFIGURED = False
_OWN_HANDLERS: list = []
_LOG_FILES: set = set()


class RedactionFilter(logging.Filter):
    def __init__(self, redactor: SecretRedactor) -> None:
        super().__init__()
        self.redactor = redactor

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # pragma: no cover - defensive
            message = str(record.msg)
        record.msg = self.redactor.redact(message)
        record.args = ()
        if record.exc_info and record.exc_text is None:
            # Do not render tracebacks through the redactor automatically; only the
            # exception text is included and is redacted by the formatter below.
            record.exc_text = self.redactor.redact(
                logging.Formatter().formatException(record.exc_info)
            )
        return True


class RedactingFormatter(logging.Formatter):
    def __init__(self, redactor: SecretRedactor, fmt: Optional[str] = None) -> None:
        super().__init__(fmt or "%(asctime)s %(levelname)s %(name)s %(message)s")
        self.redactor = redactor

    def format(self, record: logging.LogRecord) -> str:
        return self.redactor.redact(super().format(record))


def setup_logging(
    level: str = "INFO",
    log_file: Optional[Path] = None,
    secrets: Optional[SecretRedactor] = None,
    max_bytes: int = 5 * 1024 * 1024,
    backup_count: int = 3,
) -> logging.Logger:
    """Configure root logging once; safe to call repeatedly."""
    global _CONFIGURED
    redactor = secrets or get_default_redactor()
    root = logging.getLogger()
    numeric = getattr(logging, str(level).upper(), logging.INFO)
    root.setLevel(numeric)
    formatter = RedactingFormatter(redactor)

    if not _CONFIGURED:
        stream = logging.StreamHandler(sys.stderr)
        stream.setFormatter(formatter)
        stream.addFilter(RedactionFilter(redactor))
        root.addHandler(stream)
        _OWN_HANDLERS.append(stream)
        _CONFIGURED = True

    if log_file is not None:
        target = Path(log_file).expanduser()
        key = str(target.resolve()) if target.parent.exists() else str(target)
        if key not in _LOG_FILES:
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                handler = logging.handlers.RotatingFileHandler(
                    str(target), maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
                )
                handler.setFormatter(formatter)
                handler.addFilter(RedactionFilter(redactor))
                root.addHandler(handler)
                _OWN_HANDLERS.append(handler)
                _LOG_FILES.add(key)
                try:
                    os.chmod(target, 0o600)
                except OSError:
                    pass
            except OSError as exc:  # pragma: no cover - filesystem dependent
                root.warning("Could not open log file %s: %s", target, exc)

    return logging.getLogger("supnum_worker")


def reset_logging_for_tests() -> None:
    """Remove only the handlers this module installed, allowing reconfiguration."""
    global _CONFIGURED
    root = logging.getLogger()
    for handler in list(_OWN_HANDLERS):
        root.removeHandler(handler)
        try:
            handler.close()
        except Exception:
            pass
    _OWN_HANDLERS.clear()
    _LOG_FILES.clear()
    _CONFIGURED = False
