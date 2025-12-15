from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton

from app.DTO.notification import NotificationDTO


class NotificationCard(QFrame):
    mark_read_requested = pyqtSignal(int)

    def __init__(self, notification: NotificationDTO, parent: QFrame | None = None) -> None:
        super().__init__(parent)

        self.notification = notification
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(8)

        text = (
            f"Уведомление по заявке #{notification.ticket_id}"
            f"\n{notification.message}"
            f"\n{notification.created_at:%d.%m.%Y %H:%M}"
        )
        info_label = QLabel(text)
        info_label.setWordWrap(True)
        layout.addWidget(info_label, stretch=1)

        self.read_button = QPushButton("Отметить\nпрочитанным")
        self.read_button.setEnabled(not notification.is_read)
        self.read_button.clicked.connect(self._on_mark_read)
        layout.addWidget(self.read_button)

    def _on_mark_read(self) -> None:
        self.mark_read_requested.emit(self.notification.id)
        self.read_button.setEnabled(False)