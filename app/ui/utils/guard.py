from __future__ import annotations

import logging
from collections.abc import Callable

from PyQt6.QtWidgets import QMessageBox, QWidget


logger = logging.getLogger(__name__)


def run_guarded(parent: QWidget | None, fn: Callable[[], object], *, title: str = "Ошибка") -> object | None:
    try:
        return fn()
    except Exception:
        logger.exception("UI action failed")
        QMessageBox.critical(parent, title, "Произошла ошибка. Подробности в логах.")
        return None
