from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QVBoxLayout, QPushButton, QWidget

from app.DTO.user import UserDTO
from app.database.database import Database
from app.ui.forms.client.ticket_base import TicketBaseForm


class AddTicketForm(QWidget):
    """Форма создания новой заявки пользователем."""

    ticket_created = pyqtSignal()

    def __init__(self, user: UserDTO, db: Database, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.ticket_form = TicketBaseForm(self)
        layout.addWidget(self.ticket_form)

        self.submit_button = QPushButton("Создать заявку")
        self.submit_button.clicked.connect(self.on_submit)
        layout.addWidget(self.submit_button, alignment=Qt.AlignmentFlag.AlignRight)

    def on_submit(self) -> None:
        org_type, model, description = self.ticket_form.get_values()

        if not org_type or not model:
            return

        self.db.create_ticket(
            user_id=self.user.id,
            org_tech_type=org_type,
            org_tech_model=model,
            description=description or None,
        )

        self.ticket_form.clear()
        self.ticket_created.emit()
