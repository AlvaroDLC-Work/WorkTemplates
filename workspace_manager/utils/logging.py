"""Logging configuration for workspace-manager."""

from __future__ import annotations

import logging
from pathlib import Path


LOGGER_NAME = "workspace_manager"


def get_logger() -> logging.Logger:
    return logging.getLogger(LOGGER_NAME)


def setup_logging(verbose: bool = False, log_file: Path | None = None) -> logging.Logger:
    logger = get_logger()
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()
    logger.propagate = False

    level = logging.DEBUG if verbose else logging.INFO
    fmt = logging.Formatter("%(levelname)s: %(message)s")

    stream = logging.StreamHandler()
    stream.setLevel(level)
    stream.setFormatter(fmt)
    logger.addHandler(stream)

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        logger.addHandler(fh)

    return logger
