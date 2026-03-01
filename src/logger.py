"""Logging configuration for TrimmyWin."""

import logging
import os
import sys


def _get_app_root() -> str:
    """Get the root directory of the application (works for both script and exe)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def setup_logging(enable_file_logging: bool = False) -> logging.Logger:
    """
    Set up application logging.

    Args:
        enable_file_logging: If True, log to a file in the app root directory.

    Returns:
        Configured logger instance.
    """
    logger = logging.getLogger("TrimmyWin")
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if enable_file_logging:
        log_path = os.path.join(_get_app_root(), "TrimmyWin.log")
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    if not logger.handlers:
        null_handler = logging.NullHandler()
        logger.addHandler(null_handler)

    return logger


def get_logger() -> logging.Logger:
    """Get the TrimmyWin logger instance."""
    return logging.getLogger("TrimmyWin")
