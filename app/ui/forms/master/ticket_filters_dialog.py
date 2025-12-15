from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QVBoxLayout

from app.database.database import Database


class MasterTicketFiltersDialog(QDialog):
    def __init__(
        self,
        db: Database,
        parent=None,
        *,
        status_name: str | None,
        priority_name: str | None,
        only_overdue: bool,
    ) -> None:
        super().__init__(parent)
        self.db = db

        self.setWindowTitle("Фильтры")
        self.setMinimumWidth(460)

        root = QVBoxLayout(self)
        form = QFormLayout()
        root.addLayout(form)

        self.status_combo = QComboBox(self)
        self.status_combo.addItem("Все", None)
        for s in self.db.get_all_ticket_statuses():
            self.status_combo.addItem(s, s)
        form.addRow("Статус:", self.status_combo)

        self.priority_combo = QComboBox(self)
        self.priority_combo.addItem("Все", None)
        for p in self.db.get_all_ticket_priorities():
            self.priority_combo.addItem(p, p)
        form.addRow("Приоритет:", self.priority_combo)

        self.overdue_checkbox = QCheckBox("Только просроченные", self)
        form.addRow("", self.overdue_checkbox)

        self._set_current(self.status_combo, status_name, default_index=0)
        self._set_current(self.priority_combo, priority_name, default_index=0)
        self.overdue_checkbox.setChecked(bool(only_overdue))

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.Reset,
            parent=self,
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.buttons.button(QDialogButtonBox.StandardButton.Reset).clicked.connect(self._reset)
        root.addWidget(self.buttons, alignment=Qt.AlignmentFlag.AlignRight)

    def _set_current(self, combo: QComboBox, value, *, default_index: int = 0) -> None:
        idx = combo.findData(value)
        if idx < 0:
            idx = default_index
        combo.setCurrentIndex(idx)

    def _reset(self) -> None:
        self.status_combo.setCurrentIndex(0)
        self.priority_combo.setCurrentIndex(0)
        self.overdue_checkbox.setChecked(False)

    def get_values(self) -> tuple[str | None, str | None, bool]:
        return self.status_combo.currentData(), self.priority_combo.currentData(), self.overdue_checkbox.isChecked()
