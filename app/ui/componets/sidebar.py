
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QFrame,
)

from app.DTO.user import UserDTO
from app.core.config import app_config


class Sidebar(QFrame):
    navigationRequested = pyqtSignal(str)
    logoutRequested = pyqtSignal()

    def __init__(self, user: UserDTO, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.user = user

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(12)

        company_label = QLabel(f"<h1>{app_config.company_name}</h1>")
        layout.addWidget(company_label)

        user_label = QLabel(
            f"<h3>{self.user.last_name} {self.user.first_name} {self.user.patronymic}</h3>\n{self.user.role_name}"
        )
        user_label.setWordWrap(True)
        layout.addWidget(user_label)

        layout.addSpacing(10)

        self._menu_layout = QVBoxLayout()
        self._menu_layout.setSpacing(6)
        layout.addLayout(self._menu_layout)

        layout.addStretch(1)

        logout_button = QPushButton("Выйти")
        logout_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        logout_button.clicked.connect(self.logoutRequested.emit)
        layout.addWidget(logout_button)

    def set_menu_items(self, items: list[str]) -> None:
        # Очистка старых кнопок
        while self._menu_layout.count():
            item = self._menu_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)

        for text in items:
            self._add_nav_button(text)

    def _add_nav_button(self, text: str) -> None:
        btn = QPushButton(text)
        btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        btn.clicked.connect(lambda _=False, t=text: self.navigationRequested.emit(t))
        self._menu_layout.addWidget(btn)

