from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHeaderView
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QHBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
)

from app.database.database import Database
from app.DTO.user import UserDTO
from app.ui.forms.admin.user_dialog import AdminUserDialog


class AdminUsersPage(QWidget):
    def __init__(self, user: UserDTO, db: Database, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db
        self._rows: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        header_row = QHBoxLayout()
        header = QLabel("<h2>Пользователи</h2>")
        header_row.addWidget(header)
        header_row.addStretch(1)

        self.add_btn = QPushButton("Добавить")
        self.add_btn.clicked.connect(self._add)
        header_row.addWidget(self.add_btn)

        self.edit_btn = QPushButton("Редактировать")
        self.edit_btn.clicked.connect(self._edit)
        header_row.addWidget(self.edit_btn)

        self.del_btn = QPushButton("Удалить")
        self.del_btn.clicked.connect(self._delete)
        header_row.addWidget(self.del_btn)

        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.clicked.connect(self.load)
        header_row.addWidget(self.refresh_btn)

        layout.addLayout(header_row)

        self.table = QTableWidget(self)
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID", "Логин", "ФИО", "Телефон", "Роль", "role_id"])
        self.table.setColumnHidden(5, True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(self._edit)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, stretch=1)

        self.load()

    def load(self) -> None:
        users = self.db.get_all_users()
        role_map = {int(r["id"]): r["name"] for r in self.db.get_all_roles()}

        self._rows = []
        for u in users:
            self._rows.append(
                {
                    "id": u.id,
                    "username": u.username,
                    "first_name": u.first_name,
                    "last_name": u.last_name,
                    "patronymic": u.patronymic,
                    "phone": u.phone,
                    "role_id": u.role_id if u.role_id else None,
                    "role_name": role_map.get(int(u.role_id), u.role_name),
                }
            )

        self.table.setRowCount(len(self._rows))
        for r, row in enumerate(self._rows):
            fio = f"{row['last_name']} {row['first_name']} {row['patronymic']}"
            items = [
                QTableWidgetItem(str(row["id"])),
                QTableWidgetItem(row["username"]),
                QTableWidgetItem(fio),
                QTableWidgetItem(row["phone"]),
                QTableWidgetItem(row.get("role_name") or "-"),
                QTableWidgetItem(str(row.get("role_id") or "")),
            ]
            for c, it in enumerate(items):
                it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(r, c, it)

        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)


    def _selected(self) -> dict | None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._rows):
            return None
        return self._rows[row]

    def _add(self) -> None:
        dialog = AdminUserDialog(self.db, self)
        if dialog.exec():
            self.load()

    def _edit(self) -> None:
        row = self._selected()
        if not row:
            QMessageBox.warning(self, "Ошибка", "Выберите пользователя")
            return
        dialog = AdminUserDialog(self.db, self, user=row)
        if dialog.exec():
            self.load()

    def _delete(self) -> None:
        row = self._selected()
        if not row:
            QMessageBox.warning(self, "Ошибка", "Выберите пользователя")
            return

        if QMessageBox.question(self, "Подтверждение", f"Удалить пользователя {row['username']}?") != QMessageBox.StandardButton.Yes:
            return

        try:
            self.db.delete_user(int(row["id"]))
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return

        self.load()
