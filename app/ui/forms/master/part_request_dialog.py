from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QPushButton,
    QListWidget,
    QMessageBox,
    QHBoxLayout,
)

from app.DTO.user import UserDTO
from app.database.database import Database


class MasterPartRequestDialog(QDialog):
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

        self.setWindowTitle(f"Запрос запчастей по заявке #{ticket_id}")
        self.setMinimumWidth(520)

        root = QVBoxLayout(self)

        self.list_widget = QListWidget(self)
        root.addWidget(self.list_widget)

        form = QFormLayout()
        root.addLayout(form)

        self.part_name_edit = QLineEdit(self)
        form.addRow("Запчасть:", self.part_name_edit)

        self.qty_spin = QSpinBox(self)
        self.qty_spin.setRange(1, 999)
        self.qty_spin.setValue(1)
        form.addRow("Количество:", self.qty_spin)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)

        self.add_btn = QPushButton("Добавить")
        self.add_btn.clicked.connect(self._add_request)
        btn_row.addWidget(self.add_btn)

        self.close_btn = QPushButton("Закрыть")
        self.close_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.close_btn)

        root.addLayout(btn_row)

        self._load_requests()

    def _load_requests(self) -> None:
        self.list_widget.clear()
        rows = self.db.get_ticket_part_requests(self.ticket_id)
        if not rows:
            self.list_widget.addItem("Запросов пока нет")
            return

        for r in rows:
            self.list_widget.addItem(
                f"[{r['created_at']:%d.%m.%Y %H:%M}] {r['part_name']} x{r['quantity']} (пользователь #{r['created_by']})"
            )

    def _add_request(self) -> None:
        name = self.part_name_edit.text().strip()
        qty = int(self.qty_spin.value())

        if not name:
            QMessageBox.warning(self, "Ошибка", "Введите название запчасти")
            return

        try:
            self.db.add_ticket_part_request(
                ticket_id=self.ticket_id,
                part_name=name,
                quantity=qty,
                created_by=self.user.id,
            )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return

        self.part_name_edit.clear()
        self.qty_spin.setValue(1)
        self._load_requests()
