from __future__ import annotations

from PyQt6.QtCore import Qt, QDateTime
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QTextEdit,
    QVBoxLayout,
)

from app.DTO.user import UserDTO
from app.database.database import Database


class TicketFullDialogBase(QDialog):
    def __init__(
        self,
        *,
        user: UserDTO,
        db: Database,
        parent=None,
        ticket_id: int | None = None,
        title_create: str = "Создать заявку",
        title_edit: str = "Редактировать заявку",
        min_width: int = 520,
    ) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db
        self.ticket_id = ticket_id

        self.setWindowTitle(title_create if ticket_id is None else f"{title_edit} #{ticket_id}")
        self.setMinimumWidth(min_width)

        root = QVBoxLayout(self)
        self.form = QFormLayout()
        root.addLayout(self.form)

        self.client_combo = QComboBox(self)
        self.form.addRow("Клиент:", self.client_combo)

        self.org_type_edit = QLineEdit(self)
        self.form.addRow("Тип оргтехники:", self.org_type_edit)

        self.model_edit = QLineEdit(self)
        self.form.addRow("Модель:", self.model_edit)

        self.description_edit = QTextEdit(self)
        self.description_edit.setMinimumHeight(90)
        self.form.addRow("Описание:", self.description_edit)

        self.status_combo = QComboBox(self)
        self.form.addRow("Статус:", self.status_combo)

        self.priority_combo = QComboBox(self)
        self.form.addRow("Приоритет:", self.priority_combo)

        self.type_combo = QComboBox(self)
        self.form.addRow("Тип заявки:", self.type_combo)

        self.operator_combo = QComboBox(self)
        self.form.addRow("Оператор:", self.operator_combo)

        self.master_combo = QComboBox(self)
        self.form.addRow("Мастер:", self.master_combo)

        self.due_enabled = QCheckBox("Установить срок", self)
        self.due_enabled.stateChanged.connect(self._on_due_enabled_changed)

        self.due_at_edit = QDateTimeEdit(self)
        self.due_at_edit.setCalendarPopup(True)
        self.due_at_edit.setDisplayFormat("dd.MM.yyyy HH:mm")
        self.due_at_edit.setDateTime(QDateTime.currentDateTime().addDays(1))
        self.form.addRow(self.due_enabled, self.due_at_edit)
        self._on_due_enabled_changed()

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self.buttons.accepted.connect(self._on_save)
        self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons, alignment=Qt.AlignmentFlag.AlignRight)

    def _on_due_enabled_changed(self) -> None:
        self.due_at_edit.setEnabled(self.due_enabled.isChecked())

    def _select_by_text(self, combo: QComboBox, text: str | None) -> None:
        if not text:
            return
        for i in range(combo.count()):
            if combo.itemText(i) == text:
                combo.setCurrentIndex(i)
                return

    def _select_by_user_id(self, combo: QComboBox, user_id: int | None) -> None:
        if not user_id:
            return
        for i in range(combo.count()):
            data = combo.itemData(i)
            if isinstance(data, UserDTO) and data.id == user_id:
                combo.setCurrentIndex(i)
                return

    def _on_save(self) -> None:
        raise NotImplementedError
