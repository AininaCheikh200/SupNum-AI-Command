from __future__ import annotations

import logging

from supnum_worker.logging_setup import (
    RedactingFormatter,
    RedactionFilter,
    reset_logging_for_tests,
    setup_logging,
)
from supnum_worker.redaction import SecretRedactor, get_default_redactor, redact, tail


def test_registered_secret_is_redacted():
    redactor = SecretRedactor(["super-secret-value"])
    text = redactor.redact("credential=super-secret-value and more")
    assert "super-secret-value" not in text
    assert "[REDACTED]" in text


def test_common_credential_patterns_are_redacted():
    text = (
        "Authorization: Bearer abcdef123456\n"
        "X-Enrollment-Token: tokenvalue\n"
        '{"credential": "leaky-value", "lease_token": "lease-value"}\n'
        "sk-abcdefghijklmnopqrstuvwxyz\n"
    )
    cleaned = redact(text)
    for secret in ("abcdef123456", "tokenvalue", "leaky-value", "lease-value", "sk-abcdefghij"):
        assert secret not in cleaned


def test_tail_is_redacted():
    secret = "tail-secret-value"
    get_default_redactor().add(secret)
    value = tail("x" * 20 + secret, 10)
    assert secret not in value


def test_logging_filter_redacts_messages():
    redactor = SecretRedactor(["log-secret"])
    record = logging.LogRecord(
        "test", logging.INFO, __file__, 1, "value is %s", ("log-secret",), None
    )
    RedactionFilter(redactor).filter(record)
    formatter = RedactingFormatter(redactor)
    output = formatter.format(record)
    assert "log-secret" not in output
    assert "[REDACTED]" in output


def test_setup_logging_writes_redacted_file(tmp_path):
    reset_logging_for_tests()
    redactor = SecretRedactor(["file-secret"])
    logger = setup_logging("INFO", log_file=tmp_path / "worker.log", secrets=redactor)
    logger.info("token=%s", "file-secret")
    for handler in logging.getLogger().handlers:
        handler.flush()
    content = (tmp_path / "worker.log").read_text(encoding="utf-8")
    assert "file-secret" not in content
    assert "[REDACTED]" in content
    reset_logging_for_tests()
