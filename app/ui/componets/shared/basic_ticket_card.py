from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame


class BasicTicketCard(QFrame):
    ticket_clicked = pyqtSignal(int)

    def __init__(
        self,
        *,
        ticket_id: int,
        org_type: str,
        model: str,
        status: str,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.ticket_id = ticket_id

        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFrameShadow(QFrame.Shadow.Raised)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 8, 10, 8)

        header = QLabel(f"Заявка #{ticket_id}:")
        header.setWordWrap(True)
        main_layout.addWidget(header)

        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)

        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(0, 0, 0, 0)

        org_label = QLabel(f"{org_type} - {model}")
        org_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        left_layout.addWidget(org_label)

        status_label = QLabel(f"Статус: {status}")
        status_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        left_layout.addWidget(status_label)

        content_layout.addLayout(left_layout)

        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)

        def fmt(dt: datetime | None) -> str:
            return dt.strftime("%d.%m.%Y %H:%M") if isinstance(dt, datetime) else "-"

        created_label = QLabel(f"Создана: {fmt(created_at)}")
        updated_label = QLabel(f"Обновлена: {fmt(updated_at)}")
        created_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        updated_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        right_layout.addWidget(created_label)
        right_layout.addWidget(updated_label)

        content_layout.addLayout(right_layout)
        main_layout.addLayout(content_layout)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.ticket_clicked.emit(self.ticket_id)
        super().mousePressEvent(event)
