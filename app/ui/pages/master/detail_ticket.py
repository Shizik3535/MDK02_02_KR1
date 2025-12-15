from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QMessageBox, QComboBox, QFileDialog

from app.database.database import Database
from app.DTO.user import UserDTO
from app.ui.forms.master.part_request_dialog import MasterPartRequestDialog
from app.ui.forms.master.work_report_dialog import MasterWorkReportDialog
from app.ui.pages.base.ticket_detail_page_base import TicketDetailPageBase


class MasterTicketDetailPage(TicketDetailPageBase):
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

        self._load_statuses()

    def _build_header_actions(self, header: QHBoxLayout) -> None:
        self.status_combo = QComboBox(self)
        self.status_combo.setFixedWidth(240)
        header.addWidget(self.status_combo)

        self.save_status_button = QPushButton("Сохранить статус")
        self.save_status_button.clicked.connect(self._save_status)
        header.addWidget(self.save_status_button)

        self.parts_button = QPushButton("Запросить запчасти")
        self.parts_button.clicked.connect(self._open_parts)
        header.addWidget(self.parts_button)

        self.report_button = QPushButton("Отчёт о работе")
        self.report_button.clicked.connect(self._open_report)
        header.addWidget(self.report_button)

    def _load_statuses(self) -> None:
        self.status_combo.clear()
        for status in self.db.get_all_ticket_statuses():
            self.status_combo.addItem(status, status)

    def _save_status(self) -> None:
        status_name = self.status_combo.currentData()
        if not status_name:
            QMessageBox.warning(self, "Ошибка", "Выберите статус")
            return

        try:
            self.db.set_ticket_status(self.ticket_id, status_name, self.user.id)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return

        self._load_details()
        self._load_history()

    def _open_parts(self) -> None:
        dialog = MasterPartRequestDialog(self.user, self.db, self, ticket_id=self.ticket_id)
        dialog.exec()

    def _open_report(self) -> None:
        dialog = MasterWorkReportDialog(self.user, self.db, self, ticket_id=self.ticket_id)
        dialog.exec()

    def _get_details_row(self) -> dict | None:
        return self.db.get_master_ticket_details(self.ticket_id)

    def _format_details_text(self, row: dict) -> str:
        due_at = row.get("due_at")
        due_text = due_at.strftime("%d.%m.%Y %H:%M") if due_at else "не задан"
        description = row.get("description") or "(нет описания)"
        return (
            f"Клиент: {row.get('client_full_name', '-') } ({row.get('client_phone', '-')})\n"
            f"Техника: {row['org_tech_type']} / {row['org_tech_model']}\n"
            f"Статус: {row.get('status_name', '-')}\n"
            f"Приоритет: {row.get('priority_name') or 'не указан'}\n"
            f"Оператор: {row.get('operator_full_name') or 'не назначен'}\n"
            f"Срок: {due_text}\n\n"
            f"Описание:\n{description}"
        )

    def _after_details_loaded(self, row: dict) -> None:
        status_name = row.get("status_name")
        if status_name:
            for i in range(self.status_combo.count()):
                if self.status_combo.itemText(i) == status_name:
                    self.status_combo.setCurrentIndex(i)
                    break

    def _select_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Выберите файлы")
        if files:
            self._pending_attachments.extend(files)
            QMessageBox.information(self, "Файлы", f"Добавлено файлов: {len(files)}")

    def _send_message(self) -> None:
        message = self.message_edit.toPlainText().strip()
        if not message and not self._pending_attachments:
            QMessageBox.warning(self, "Ошибка", "Введите сообщение или прикрепите файлы")
            return

        try:
            self.db.add_ticket_comment(
                ticket_id=self.ticket_id,
                user_id=self.user.id,
                message=message or "(вложение)",
                attachments=self._pending_attachments,
            )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return

        self.message_edit.clear()
        self._pending_attachments = []
        self._load_chat()
        self._load_history()
