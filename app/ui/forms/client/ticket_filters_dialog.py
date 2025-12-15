from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QVBoxLayout

from app.database.database import Database


class ClientTicketFiltersDialog(QDialog):
    def __init__(
        self,
        db: Database,
        parent=None,
        *,
        status_name: str | None,
        sort_mode: str,
    ) -> None:
        super().__init__(parent)
        self.db = db

        self.setWindowTitle("Фильтры")
        self.setMinimumWidth(420)

        root = QVBoxLayout(self)
        form = QFormLayout()
        root.addLayout(form)

        self.status_combo = QComboBox(self)
        self.status_combo.addItem("Все статусы", None)
        for s in self.db.get_all_ticket_statuses():
            self.status_combo.addItem(s, s)
        form.addRow("Статус:", self.status_combo)

        self.sort_combo = QComboBox(self)
        self.sort_combo.addItem("Сначала новые", "created_desc")
        self.sort_combo.addItem("Сначала старые", "created_asc")
        self.sort_combo.addItem("ID по возрастанию", "id_asc")
        self.sort_combo.addItem("ID по убыванию", "id_desc")
        self.sort_combo.addItem("Тип A→Я", "type_asc")
        self.sort_combo.addItem("Тип Я→A", "type_desc")
        self.sort_combo.addItem("Модель A→Я", "model_asc")
        self.sort_combo.addItem("Модель Я→A", "model_desc")
        form.addRow("Сортировка:", self.sort_combo)

        self._set_current(self.status_combo, status_name, default_index=0)
        self._set_current(self.sort_combo, sort_mode, default_index=0)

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
        self.sort_combo.setCurrentIndex(0)

    def get_values(self) -> tuple[str | None, str]:
        return self.status_combo.currentData(), str(self.sort_combo.currentData())
