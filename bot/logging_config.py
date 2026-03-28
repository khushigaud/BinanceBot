"""
logging_config.py
=================
Centralized logging setup for the trading bot.
Outputs structured logs to both console and a rotating log file.
"""

import logging
import logging.handlers
import os
from pathlib import Path


def setup_logging(
    log_level: str = "INFO",
    log_dir: str = "logs",
    log_file: str = "bot.log",
    max_bytes: int = 5 * 1024 * 1024,   # 5 MB
    backup_count: int = 3,
) -> logging.Logger:
    """
    Configure and return the root logger for the trading bot.

    Args:
        log_level:    Logging level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_dir:      Directory where the log file will be stored.
        log_file:     Name of the log file.
        max_bytes:    Maximum size of each log file before rotation.
        backup_count: Number of rotated backup files to keep.

    Returns:
        Configured Logger instance named 'trading_bot'.
    """
    # Ensure log directory exists
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("trading_bot")
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Prevent duplicate handlers if called multiple times
    if logger.handlers:
        return logger

    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(fmt=fmt, datefmt=datefmt)

    # ── Rotating File Handler ───────────────────────────────────────────────
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_path / log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    # ── Console Handler (INFO and above) ───────────────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.WARNING)   # keep console clean; CLI prints its own output

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


# Module-level logger used by other bot modules
logger = setup_logging()
