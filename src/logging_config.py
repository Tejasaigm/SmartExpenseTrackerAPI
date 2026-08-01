"""
Centralized logging configuration.

All modules obtain loggers via ``logging.getLogger(__name__)`` after
``configure_logging`` has been called once at application startup. This
avoids scattering ``print()`` statements throughout the codebase and gives
operators a single place to control log formatting and verbosity.
"""

from __future__ import annotations

import logging
import sys

from src.config import get_settings

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False


def configure_logging() -> None:
    """Configure the root logger exactly once per process.

    Subsequent calls are no-ops, which makes this function safe to call
    from both the application entry point and the test suite without
    duplicating log handlers.
    """

    global _configured
    if _configured:
        return

    settings = get_settings()
    root_logger = logging.getLogger()
    root_logger.setLevel(settings.log_level)

    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setFormatter(logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT))

    # Avoid duplicate handlers if this were ever invoked more than once
    # before the guard flag was set (e.g. concurrent import edge cases).
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    _configured = True
