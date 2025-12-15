from __future__ import annotations

import logging
import os
from pathlib import Path


def setup_logging(*, level: int | None = None) -> None:
    log_level = level
    if log_level is None:
        env = os.getenv("APP_LOG_LEVEL", "INFO").upper()
        log_level = getattr(logging, env, logging.INFO)

    root = logging.getLogger()
    if root.handlers:
        root.setLevel(log_level)
        return

    root.setLevel(log_level)

    formatter = logging.Formatter(
        fmt="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setLevel(log_level)
    console.setFormatter(formatter)
    root.addHandler(console)

    try:
        log_dir = Path(".logs")
        log_dir.mkdir(exist_ok=True)
        file_handler = logging.FileHandler(log_dir / "app.log", encoding="utf-8")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except Exception:
        # If file logging fails, keep console logging.
        pass
