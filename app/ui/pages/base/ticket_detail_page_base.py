from __future__ import annotations

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QLabel,
    QHBoxLayout,
    QTabWidget,
    QWidget,
    QListWidget,
    QListWidgetItem,
    QTextEdit,
    QPushButton,
    QFileDialog,
    QMessageBox,
)

from app.database.database import Database
from app.DTO.user import UserDTO


class TicketDetailPageBase(QFrame):
    def __init__(
        self,
        *,
        ticket_id: int,
        user: UserDTO,
        db: Database,
        parent: QWidget | None = None,
        title: str,
    ) -> None:
        super().__init__(parent)
        self.ticket_id = ticket_id
        self.user = user
        self.db = db

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        header = QHBoxLayout()
        self.title_label = QLabel(title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header.addWidget(self.title_label)
        header.addStretch(1)
        self._build_header_actions(header)
        layout.addLayout(header)

        self.tabs = QTabWidget(self)
        layout.addWidget(self.tabs)

        info_tab = QWidget()
        info_layout = QVBoxLayout(info_tab)
        self._build_info_actions(info_layout)
        self.info_label = QLabel()
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.info_label.setWordWrap(True)
        info_layout.addWidget(self.info_label)
        self.tabs.addTab(info_tab, "Информация")

        history_tab = QWidget()
        history_layout = QVBoxLayout(history_tab)
        self.history_list = QListWidget()
        history_layout.addWidget(self.history_list)
        self.tabs.addTab(history_tab, "История")

        chat_tab = QWidget()
        chat_layout = QVBoxLayout(chat_tab)
        self.chat_list = QListWidget()
        chat_layout.addWidget(self.chat_list)

        self.message_edit = QTextEdit()
        self.message_edit.setPlaceholderText("Напишите сообщение...")
        self.message_edit.setFixedHeight(80)
        chat_layout.addWidget(self.message_edit)

        chat_controls = QHBoxLayout()
        self.attach_button = QPushButton("Прикрепить файлы")
        self.attach_button.clicked.connect(self._select_files)
        chat_controls.addWidget(self.attach_button)

        self.send_button = QPushButton("Отправить")
        self.send_button.clicked.connect(self._send_message)
        chat_controls.addWidget(self.send_button)

        chat_layout.addLayout(chat_controls)
        self.tabs.addTab(chat_tab, "Чат")

        self._pending_attachments: list[str] = []
        self.chat_list.itemDoubleClicked.connect(self._open_attachment)

        self._load_details()
        self._load_history()
        self._load_chat()

    def _build_header_actions(self, header: QHBoxLayout) -> None:
        return

    def _build_info_actions(self, info_layout: QVBoxLayout) -> None:
        return

    def _get_details_row(self) -> dict | None:
        raise NotImplementedError

    def _format_details_text(self, row: dict) -> str:
        raise NotImplementedError

    def _after_details_loaded(self, row: dict) -> None:
        return

    def _load_details(self) -> None:
        row = self._get_details_row()
        if not row:
            self.info_label.setText("Заявка не найдена")
            return
        self.info_label.setText(self._format_details_text(row))
        self._after_details_loaded(row)

    def _load_history(self) -> None:
        self.history_list.clear()
        history = self.db.get_ticket_history(self.ticket_id)

        if not history:
            self.history_list.addItem("История пуста")
            return

        for item in history:
            text = f"[{item.created_at:%d.%m.%Y %H:%M}] Пользователь #{item.user_id}: {item.action}"
            self.history_list.addItem(text)

    def _load_chat(self) -> None:
        self.chat_list.clear()
        comments = self.db.get_ticket_comments(self.ticket_id)

        if not comments:
            self.chat_list.addItem("Сообщений нет")
            return

        for c in comments:
            msg_text = f"[{c.created_at:%d.%m.%Y %H:%M}] Пользователь #{c.user_id}: {c.message}"
            msg_item = QListWidgetItem(msg_text)
            msg_item.setData(Qt.ItemDataRole.UserRole, None)
            self.chat_list.addItem(msg_item)

            for a in c.attachments:
                att = QListWidgetItem(f"  [file] {a.file_path}")
                att.setData(Qt.ItemDataRole.UserRole, a.file_path)
                self.chat_list.addItem(att)

    def _select_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Выберите файлы")
        if files:
            self._pending_attachments.extend(files)

    def _send_message(self) -> None:
        message = self.message_edit.toPlainText().strip()
        if not message and not self._pending_attachments:
            QMessageBox.warning(self, "Ошибка", "Введите сообщение или прикрепите файлы")
            return

        self.db.add_ticket_comment(
            ticket_id=self.ticket_id,
            user_id=self.user.id,
            message=message or "(вложение)",
            attachments=self._pending_attachments,
        )

        self.message_edit.clear()
        self._pending_attachments = []
        self._load_chat()
        self._load_history()

    def _open_attachment(self, item: QListWidgetItem) -> None:
        file_path = item.data(Qt.ItemDataRole.UserRole)
        if not file_path:
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
