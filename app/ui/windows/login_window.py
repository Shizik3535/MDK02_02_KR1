from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
)

from app.database.database import Database
from app.DTO.user import UserDTO
from app.ui.windows.main_window import MainWindow
from app.core.config import app_config


class LoginWindow(QMainWindow):
    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db

        self.setWindowTitle(f"{app_config.company_name} - Авторизация")
        self.setFixedSize(340, 180)

        central_widget = QWidget(self)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(10)

        form_layout = QFormLayout()
        form_layout.setContentsMargins(0, 0, 0, 0)
        form_layout.setSpacing(10)

        self.username_edit = QLineEdit()
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)

        form_layout.addRow("Логин:", self.username_edit)
        form_layout.addRow("Пароль:", self.password_edit)

        main_layout.addLayout(form_layout)

        login_button = QPushButton("Войти")
        login_button.clicked.connect(self.on_login)
        main_layout.addWidget(login_button, alignment=Qt.AlignmentFlag.AlignCenter)

        self.setCentralWidget(central_widget)

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.on_login()
        else:
            super().keyPressEvent(event)

    def on_login(self) -> None:
        username = self.username_edit.text().strip()
        password = self.password_edit.text()

        if not username or not password:
            QMessageBox.warning(self, "Ошибка", "Введите логин и пароль")
            return

        try:
            user = self.db.authenticate(username, password)
        except Exception as exc:  # pragma: no cover - GUI alert
            QMessageBox.critical(self, "Ошибка подключения", f"Не удалось выполнить авторизацию: {exc}")
            return

        if user is None:
            QMessageBox.critical(self, "Ошибка", "Неверный логин или пароль")
            return

        app_config.last_username = user.username

        self.open_main_window(user)

    def open_main_window(self, user: UserDTO) -> None:
        self.hide()
        self.main_window = MainWindow(user, self.db)
        self.main_window.show()

