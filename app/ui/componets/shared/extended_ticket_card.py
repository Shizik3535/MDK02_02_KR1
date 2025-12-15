from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import QFrame, QVBoxLayout, QLabel, QHBoxLayout

from app.DTO.ticket import OperatorTicketDTO


class ExtendedTicketCard(QFrame):
    clicked = pyqtSignal(int)

    def __init__(
        self,
        ticket: OperatorTicketDTO,
        parent: QFrame | None = None,
        *,
        show_master: bool = True,
    ) -> None:
        super().__init__(parent)
        self.ticket = ticket
        self._show_master = show_master

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(6)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        title_label = QLabel(f"<b>Заявка #{ticket.id}</b>")
        status_label = QLabel(ticket.status_name)
        title_row.addWidget(title_label)
        title_row.addStretch(1)
        title_row.addWidget(status_label)
        layout.addLayout(title_row)

        client_label = QLabel(f"Клиент: {ticket.client_full_name} ({ticket.client_phone})")
        tech_label = QLabel(f"Техника: {ticket.org_tech_type} / {ticket.org_tech_model}")
        priority_text = ticket.priority_name or "не указан"
        priority_label = QLabel(f"Приоритет: {priority_text}")

        for lbl in (client_label, tech_label, priority_label):
            lbl.setWordWrap(True)
            layout.addWidget(lbl)

        if self._show_master:
            assigned_text = ticket.master_full_name or "не назначен"
            master_label = QLabel(f"Мастер: {assigned_text}")
            master_label.setWordWrap(True)
            layout.addWidget(master_label)

        operator_text = ticket.operator_full_name or "не назначен"
        operator_label = QLabel(f"Оператор: {operator_text}")
        operator_label.setWordWrap(True)
        layout.addWidget(operator_label)

        if ticket.due_at is None:
            due_text = "не задан"
            overdue = False
        else:
            due_text = ticket.due_at.strftime("%d.%m.%Y %H:%M")
            overdue = ticket.due_at < datetime.now(ticket.due_at.tzinfo)

        due_label = QLabel(f"Срок: {due_text}")
        layout.addWidget(due_label)

        if overdue:
            overdue_label = QLabel("ПРОСРОЧЕНО")
            overdue_label.setStyleSheet("color: #ff6b6b; font-weight: bold;")
            layout.addWidget(overdue_label)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.ticket.id)
        super().mouseReleaseEvent(event)
