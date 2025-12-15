from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QTextEdit,
    QSpinBox,
    QPushButton,
    QListWidget,
    QMessageBox,
    QHBoxLayout,
)

from app.DTO.user import UserDTO
from app.database.database import Database


class MasterWorkReportDialog(QDialog):
    def __init__(
        self,
        user: UserDTO,
        db: Database,
        parent=None,
        *,
        ticket_id: int,
    ) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db
        self.ticket_id = ticket_id

        self.setWindowTitle(f"Отчёт о выполненной работе по заявке #{ticket_id}")
        self.setMinimumWidth(600)

        root = QVBoxLayout(self)

        self.list_widget = QListWidget(self)
        root.addWidget(self.list_widget)

        form = QFormLayout()
        root.addLayout(form)

        self.desc_edit = QTextEdit(self)
        self.desc_edit.setMinimumHeight(120)
        form.addRow("Описание работ:", self.desc_edit)

        self.time_spin = QSpinBox(self)
        self.time_spin.setRange(0, 100000)
        self.time_spin.setValue(0)
        form.addRow("Затрачено минут:", self.time_spin)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)

        self.add_btn = QPushButton("Сохранить")
        self.add_btn.clicked.connect(self._add_report)
        btn_row.addWidget(self.add_btn)

        self.close_btn = QPushButton("Закрыть")
        self.close_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.close_btn)

        root.addLayout(btn_row)

        self._load_reports()

    def _load_reports(self) -> None:
        self.list_widget.clear()
        rows = self.db.get_ticket_work_reports(self.ticket_id)
        if not rows:
            self.list_widget.addItem("Отчётов пока нет")
            return

        for r in rows:
            time_text = f", {r['time_spent_minutes']} мин" if r.get('time_spent_minutes') is not None else ""
            self.list_widget.addItem(
                f"[{r['created_at']:%d.%m.%Y %H:%M}] пользователь #{r['created_by']}{time_text}: {r['description']}"
            )

    def _add_report(self) -> None:
        desc = self.desc_edit.toPlainText().strip()
        minutes = int(self.time_spin.value())

        if not desc:
            QMessageBox.warning(self, "Ошибка", "Введите описание выполненной работы")
            return

        try:
            self.db.add_ticket_work_report(
                ticket_id=self.ticket_id,
                description=desc,
                time_spent_minutes=minutes or None,
                created_by=self.user.id,
            )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return

        self.desc_edit.clear()
        self.time_spin.setValue(0)
        self._load_reports()
