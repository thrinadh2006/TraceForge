import logging
import os

from logging.handlers import RotatingFileHandler


def setup_logging():

    os.makedirs("logs", exist_ok=True)

    log_format = (
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "%(message)s"
    )

    formatter = logging.Formatter(log_format)

    # Console logging
    console_handler = logging.StreamHandler()

    console_handler.setFormatter(formatter)

    # File logging
    file_handler = RotatingFileHandler(
        filename="logs/traceforge.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )

    file_handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger()

    root_logger.setLevel(logging.INFO)

    if not root_logger.handlers:

        root_logger.addHandler(console_handler)

        root_logger.addHandler(file_handler)