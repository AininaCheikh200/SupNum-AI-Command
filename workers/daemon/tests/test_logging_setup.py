from __future__ import annotations

import logging

from supnum_worker import logging_setup


def test_late_log_file_is_attached_after_initial_setup(tmp_path):
    logging_setup.reset_logging_for_tests()
    try:
        logging_setup.setup_logging("INFO")
        log_file = tmp_path / "worker.log"
        logger = logging_setup.setup_logging("DEBUG", log_file=log_file)
        logger.info("hello from the worker")
        assert "hello from the worker" in log_file.read_text(encoding="utf-8")
        assert logging.getLogger().level == logging.DEBUG
    finally:
        logging_setup.reset_logging_for_tests()


def test_repeated_setup_does_not_duplicate_file_handlers(tmp_path):
    logging_setup.reset_logging_for_tests()
    try:
        log_file = tmp_path / "worker.log"
        logging_setup.setup_logging("INFO", log_file=log_file)
        before = len(logging_setup._OWN_HANDLERS)
        logging_setup.setup_logging("INFO", log_file=log_file)
        assert len(logging_setup._OWN_HANDLERS) == before
    finally:
        logging_setup.reset_logging_for_tests()
