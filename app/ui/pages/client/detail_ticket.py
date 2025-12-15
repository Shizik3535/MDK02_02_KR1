from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QHBoxLayout,
    QDialog,
    QDialogButtonBox,
)

from app.database.database import Database
from app.DTO.user import UserDTO
from app.ui.forms.client.ticket_base import TicketBaseForm
from app.ui.pages.base.ticket_detail_page_base import TicketDetailPageBase


class DetailTicketPage(TicketDetailPageBase):
    ticket_updated = pyqtSignal()
    ticket_deleted = pyqtSignal()

    def __init__(
        self,
        ticket_id: int,
        user: UserDTO,
        db: Database,
        parent: QWidget | None = None,
    ) -> None:
        self._current_details: dict | None = None
        super().__init__(
            ticket_id=ticket_id,
            user=user,
            db=db,
            parent=parent,
            title=f"Детали заявки #{ticket_id}",
        )

    def _build_info_actions(self, info_layout: QVBoxLayout) -> None:
        button_bar = QHBoxLayout()
        button_bar.addStretch(1)

        self.edit_button = QPushButton("Редактировать")
        self.edit_button.clicked.connect(self._open_edit_dialog)
        button_bar.addWidget(self.edit_button)

        self.delete_button = QPushButton("Удалить")
        self.delete_button.clicked.connect(self._confirm_delete)
        button_bar.addWidget(self.delete_button)

        info_layout.addLayout(button_bar)

    def _get_details_row(self) -> dict | None:
        return self.db.get_ticket_details(self.ticket_id)

    def _format_details_text(self, row: dict) -> str:
        description = row.get("description") or "(нет описания)"
        return (
            f"Тип техники: {row['org_tech_type']}\n"
            f"Модель: {row['org_tech_model']}\n"
            f"Статус: {row['status_name']}\n\n"
            f"Описание проблемы:\n{description}"
        )

    def _after_details_loaded(self, row: dict) -> None:
        self._current_details = row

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

    def _open_edit_dialog(self) -> None:
        if not self._current_details:
            QMessageBox.warning(self, "Нет данных", "Не удалось загрузить данные заявки.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Редактировать заявку")
        layout = QVBoxLayout(dialog)

        form = TicketBaseForm(dialog)
        form.type_edit.setText(self._current_details.get("org_tech_type", ""))
        form.model_edit.setText(self._current_details.get("org_tech_model", ""))
        form.description_edit.setPlainText(self._current_details.get("description", ""))
        layout.addWidget(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel,
            parent=dialog,
        )
        layout.addWidget(buttons)

        def on_accept() -> None:
            org_type, model, description = form.get_values()
            if not org_type or not model:
                QMessageBox.warning(dialog, "Ошибка", "Заполните тип и модель техники.")
                return

            self.db.update_ticket(
                ticket_id=self.ticket_id,
                org_tech_type=org_type,
                org_tech_model=model,
                description=description or None,
                user_id=self.user.id,
            )

            dialog.accept()
            self._load_details()
            self.ticket_updated.emit()

        buttons.accepted.connect(on_accept)
        buttons.rejected.connect(dialog.reject)

        dialog.exec()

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

