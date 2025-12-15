from __future__ import annotations

from PyQt6.QtCore import QDateTime
from PyQt6.QtWidgets import QComboBox, QMessageBox

from app.DTO.user import UserDTO
from app.database.database import Database
from app.ui.forms.shared.ticket_full_dialog_base import TicketFullDialogBase


class OperatorTicketDialog(TicketFullDialogBase):
    def __init__(
        self,
        user: UserDTO,
        db: Database,
        parent=None,
        *,
        ticket_id: int | None = None,
    ) -> None:
        super().__init__(
            user=user,
            db=db,
            parent=parent,
            ticket_id=ticket_id,
            title_create="Создать заявку",
            title_edit="Редактировать заявку",
            min_width=520,
        )
        self._load_reference()
        if self.ticket_id is not None:
            self._load_ticket()

    def _load_reference(self) -> None:
        # clients
        self.client_combo.clear()
        for u in self.db.get_users_by_role("Заказчик"):
            self.client_combo.addItem(
                f"{u.last_name} {u.first_name} {u.patronymic} ({u.phone})",
                u,
            )

        # status
        self.status_combo.clear()
        for status in self.db.get_all_ticket_statuses():
            self.status_combo.addItem(status, status)

        # priority
        self.priority_combo.clear()
        self.priority_combo.addItem("(не указан)", None)
        for pr in self.db.get_all_ticket_priorities():
            self.priority_combo.addItem(pr, pr)

        # types
        self.type_combo.clear()
        self.type_combo.addItem("(не указан)", None)
        for t in self.db.get_all_ticket_types():
            self.type_combo.addItem(t, t)

        # operator
        self.operator_combo.clear()
        self.operator_combo.addItem("(не указан)", None)
        operators = self.db.get_users_by_role("Оператор")
        for op in operators:
            self.operator_combo.addItem(f"{op.last_name} {op.first_name} {op.patronymic}", op)

        # set current user as default operator if possible
        for i in range(self.operator_combo.count()):
            data = self.operator_combo.itemData(i)
            if isinstance(data, UserDTO) and data.id == self.user.id:
                self.operator_combo.setCurrentIndex(i)
                break

        # master
        self.master_combo.clear()
        self.master_combo.addItem("(не указан)", None)
        for m in self.db.get_users_by_role("Мастер"):
            self.master_combo.addItem(f"{m.last_name} {m.first_name} {m.patronymic}", m)

    def _load_ticket(self) -> None:
        data = self.db.get_operator_ticket_edit_data(self.ticket_id)
        if not data:
            QMessageBox.warning(self, "Ошибка", "Не удалось загрузить заявку")
            return

        # text fields
        self.org_type_edit.setText(data.get("org_tech_type", ""))
        self.model_edit.setText(data.get("org_tech_model", ""))
        self.description_edit.setPlainText(data.get("description") or "")

        # select combos
        self._select_by_user_id(self.client_combo, data.get("user_id"))
        self._select_by_user_id(self.operator_combo, data.get("operator_id"))
        self._select_by_user_id(self.master_combo, data.get("master_id"))

        self._select_by_text(self.status_combo, data.get("status_name"))
        self._select_by_text(self.priority_combo, data.get("priority_name"))
        self._select_by_text(self.type_combo, data.get("ticket_type_name"))

        due_at = data.get("due_at")
        if due_at:
            self.due_enabled.setChecked(True)
            self.due_at_edit.setDateTime(QDateTime(due_at))
        else:
            self.due_enabled.setChecked(False)

    def _on_save(self) -> None:
        client = self.client_combo.currentData()
        if not isinstance(client, UserDTO):
            QMessageBox.warning(self, "Ошибка", "Выберите клиента")
            return

        org_type = self.org_type_edit.text().strip()
        model = self.model_edit.text().strip()
        description = self.description_edit.toPlainText().strip() or None

        if not org_type or not model:
            QMessageBox.warning(self, "Ошибка", "Заполните тип и модель техники")
            return

        status_name = self.status_combo.currentData()
        if not status_name:
            QMessageBox.warning(self, "Ошибка", "Выберите статус")
            return

        priority_name = self.priority_combo.currentData()
        ticket_type_name = self.type_combo.currentData()

        operator = self.operator_combo.currentData()
        operator_id = operator.id if isinstance(operator, UserDTO) else None

        master = self.master_combo.currentData()
        master_id = master.id if isinstance(master, UserDTO) else None

        due_at = self.due_at_edit.dateTime().toPyDateTime() if self.due_enabled.isChecked() else None

        try:
            if self.ticket_id is None:
                self.db.create_ticket_full(
                    client_id=client.id,
                    org_tech_type=org_type,
                    org_tech_model=model,
                    description=description,
                    status_name=status_name,
                    priority_name=priority_name,
                    ticket_type_name=ticket_type_name,
                    operator_id=operator_id,
                    master_id=master_id,
                    due_at=due_at,
                    actor_id=self.user.id,
                )
            else:
                self.db.update_ticket_full(
                    ticket_id=self.ticket_id,
                    client_id=client.id,
                    org_tech_type=org_type,
                    org_tech_model=model,
                    description=description,
                    status_name=status_name,
                    priority_name=priority_name,
                    ticket_type_name=ticket_type_name,
                    operator_id=operator_id,
                    master_id=master_id,
                    due_at=due_at,
                    actor_id=self.user.id,
                )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return

        self.accept()
