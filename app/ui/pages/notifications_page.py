from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QFrame, QWidget, QVBoxLayout, QLabel, QScrollArea

from app.DTO.user import UserDTO
from app.database.database import Database
from app.ui.componets.notification_card import NotificationCard


class NotificationsPage(QFrame):
    def __init__(self, user: UserDTO, db: Database, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        title = QLabel("<h2>Оповещения</h2>")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(title)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        layout.addWidget(self.scroll, stretch=1)

        self.container = QWidget(self.scroll)
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(6)
        self.scroll.setWidget(self.container)

        self._timer = QTimer(self)
        self._timer.setInterval(5000)
        self._timer.timeout.connect(self.load_notifications)

        self.load_notifications()
        self._timer.start()

    def load_notifications(self) -> None:
        # очистить предыдущие карточки
        while self.container_layout.count():
            item = self.container_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)

        notifications = self.db.get_user_notifications(self.user.id)

        for notification in notifications:
            card = NotificationCard(notification, self.container)
            card.mark_read_requested.connect(self._on_mark_read)
            self.container_layout.addWidget(card)

        self.container_layout.addStretch(1)

    def _on_mark_read(self, notification_id: int) -> None:
        self.db.mark_notification_read(notification_id)
        self.load_notifications()

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        if self._timer.isActive() is False:
            self._timer.start()

    def hideEvent(self, event) -> None:  # type: ignore[override]
        if self._timer.isActive():
            self._timer.stop()
        super().hideEvent(event)
