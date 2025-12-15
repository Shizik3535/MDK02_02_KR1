from PyQt6.QtWidgets import QApplication
from qt_material import apply_stylesheet
import sys

from app.database.database import Database
from app.ui.windows.login_window import LoginWindow
from app.ui.windows.main_window import MainWindow
from app.core.config import app_config
from app.core.logging_config import setup_logging


def main() -> None:
    setup_logging()
    app = QApplication(sys.argv)

    apply_stylesheet(app, theme="dark_red.xml")

    app.setApplicationName(app_config.company_name)

    db = Database()

    window = None
    last_username = app_config.last_username
    if last_username:
        user = db.get_user_by_username(last_username)
        if user is not None:
            window = MainWindow(user, db)

    if window is None:
        window = LoginWindow(db)

    window.show()

    app.exec()


if __name__ == "__main__":
    main()
