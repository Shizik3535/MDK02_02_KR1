from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from app.database.database import Database


class AdminUserDialog(QDialog):
    def __init__(
        self,
        db: Database,
        parent=None,
        *,
        user: dict | None = None,
    ) -> None:
        super().__init__(parent)
        self.db = db
        self._user = user

        self.setWindowTitle("Добавить пользователя" if user is None else f"Редактировать пользователя #{user.get('id')}")
        self.setMinimumWidth(520)

        root = QVBoxLayout(self)
        self.form = QFormLayout()
        root.addLayout(self.form)

        self.username_edit = QLineEdit(self)
        self.form.addRow("Логин:", self.username_edit)

        self.password_edit = QLineEdit(self)
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.form.addRow("Пароль:", self.password_edit)

        self.first_name_edit = QLineEdit(self)
        self.form.addRow("Имя:", self.first_name_edit)

        self.last_name_edit = QLineEdit(self)
        self.form.addRow("Фамилия:", self.last_name_edit)

        self.patronymic_edit = QLineEdit(self)
        self.form.addRow("Отчество:", self.patronymic_edit)

        self.phone_edit = QLineEdit(self)
        self.form.addRow("Телефон:", self.phone_edit)

        self.role_combo = QComboBox(self)
        self.form.addRow("Роль:", self.role_combo)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self.buttons.accepted.connect(self._on_save)
        self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons, alignment=Qt.AlignmentFlag.AlignRight)

        self._load_roles()
        if user is not None:
            self._load_user(user)

    def _load_roles(self) -> None:
        self.role_combo.clear()
        self.role_combo.addItem("(не указана)", None)
        for r in self.db.get_all_roles():
            self.role_combo.addItem(r["name"], int(r["id"]))

    def _load_user(self, user: dict) -> None:
        self.username_edit.setText(user.get("username") or "")
        self.first_name_edit.setText(user.get("first_name") or "")
        self.last_name_edit.setText(user.get("last_name") or "")
        self.patronymic_edit.setText(user.get("patronymic") or "")
        self.phone_edit.setText(user.get("phone") or "")

        role_id = user.get("role_id")
        for i in range(self.role_combo.count()):
            if self.role_combo.itemData(i) == role_id:
                self.role_combo.setCurrentIndex(i)
                break

        self.password_edit.setPlaceholderText("(не менять)")

    def _on_save(self) -> None:
        username = self.username_edit.text().strip()
        password = self.password_edit.text().strip() or None
        first_name = self.first_name_edit.text().strip()
        last_name = self.last_name_edit.text().strip()
        patronymic = self.patronymic_edit.text().strip()
        phone = self.phone_edit.text().strip()
        role_id = self.role_combo.currentData()

        if not username:
            QMessageBox.warning(self, "Ошибка", "Введите логин")
            return

        if self._user is None and not password:
            QMessageBox.warning(self, "Ошибка", "Введите пароль")
            return

        if not first_name or not last_name or not patronymic or not phone:
            QMessageBox.warning(self, "Ошибка", "Заполните ФИО и телефон")
            return

        try:
            if self._user is None:
                self.db.create_user(
                    username=username,
                    password=password or "",
                    first_name=first_name,
                    last_name=last_name,
                    patronymic=patronymic,
                    phone=phone,
                    role_id=role_id,
                )
            else:
                self.db.update_user(
                    user_id=int(self._user["id"]),
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    patronymic=patronymic,
                    phone=phone,
                    role_id=role_id,
                    new_password=password,
                )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return

        self.accept()
