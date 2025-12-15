from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QMessageBox, QFileDialog

from app.database.database import Database
from app.DTO.user import UserDTO
from app.ui.forms.operator.ticket_dialog import OperatorTicketDialog
from app.ui.pages.base.ticket_detail_page_base import TicketDetailPageBase


class OperatorTicketDetailPage(TicketDetailPageBase):
    ticket_deleted = pyqtSignal()

    def __init__(
        self,
        ticket_id: int,
        user: UserDTO,
        db: Database,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            ticket_id=ticket_id,
            user=user,
            db=db,
            parent=parent,
            title=f"Карточка заявки #{ticket_id}",
        )

    def _build_header_actions(self, header: QHBoxLayout) -> None:
        self.edit_button = QPushButton("Редактировать")
        self.edit_button.clicked.connect(self._open_edit)
        header.addWidget(self.edit_button)

        self.delete_button = QPushButton("Удалить")
        self.delete_button.clicked.connect(self._confirm_delete)
        header.addWidget(self.delete_button)

    def _get_details_row(self) -> dict | None:
        return self.db.get_ticket_details(self.ticket_id)

    def _format_details_text(self, row: dict) -> str:
        description = row.get("description") or "(нет описания)"
        due_at = row.get("due_at")
        due_text = due_at.strftime("%d.%m.%Y %H:%M") if due_at else "не задан"
        return (
            f"Тип техники: {row['org_tech_type']}\n"
            f"Модель: {row['org_tech_model']}\n"
            f"Статус: {row['status_name']}\n\n"
            f"Срок: {due_text}\n\n"
            f"Описание:\n{description}"
        )

    def _open_edit(self) -> None:
        dialog = OperatorTicketDialog(self.user, self.db, self, ticket_id=self.ticket_id)
        if dialog.exec():
            self._load_details()
            self._load_history()

    def _select_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Выберите файлы")
        if files:
            self._pending_attachments = files

    def _send_message(self) -> None:
        message = self.message_edit.toPlainText().strip()
        if not message:
            QMessageBox.warning(self, "Пустое сообщение", "Введите текст сообщения.")
            return

        self.db.add_ticket_comment(
            ticket_id=self.ticket_id,
            user_id=self.user.id,
            message=message,
            attachments=self._pending_attachments,
        )

        self.message_edit.clear()
        self._pending_attachments = []
        self._load_chat()
        self._load_history()

    def _confirm_delete(self) -> None:
        answer = QMessageBox.question(
            self,
            "Удалить заявку",
            "Вы уверены, что хотите удалить эту заявку?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.db.delete_ticket(self.ticket_id, self.user.id)
        QMessageBox.information(self, "Удалено", "Заявка удалена.")
        self.ticket_deleted.emit()
