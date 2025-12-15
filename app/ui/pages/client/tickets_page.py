from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QDialog, QVBoxLayout

from app.DTO.user import UserDTO
from app.DTO.ticket import TicketDTO
from app.database.database import Database
from app.ui.componets.client.ticket_card import TicketCard
from app.ui.forms.client.add_ticket_form import AddTicketForm
from app.ui.forms.client.ticket_filters_dialog import ClientTicketFiltersDialog
from app.ui.pages.base.ticket_list_page_base import TicketListPageBase


class UserTicketsPage(TicketListPageBase):
    def __init__(self, user: UserDTO, db: Database, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db

        self._status_name: str | None = None
        self._sort_mode: str = "created_desc"

        self.load_items()

    def get_title_html(self) -> str:
        return "<h2>Мои заявки</h2>"

    def get_search_placeholder(self) -> str:
        return "Поиск по типу, модели или статусу..."

    def _build_header_actions(self, header_row: QHBoxLayout) -> None:
        add_button = QPushButton("Создать заявку", self)
        add_button.clicked.connect(self.open_create_ticket_dialog)
        header_row.addWidget(add_button)

    def open_filters(self) -> None:
        dialog = ClientTicketFiltersDialog(
            self.db,
            self,
            status_name=self._status_name,
            sort_mode=self._sort_mode,
        )
        if dialog.exec():
            self._status_name, self._sort_mode = dialog.get_values()
            self.load_items()

    def open_create_ticket_dialog(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Новая заявка")

        layout = QVBoxLayout(dialog)
        form = AddTicketForm(self.user, self.db, dialog)
        layout.addWidget(form)

        form.ticket_created.connect(dialog.accept)

        if dialog.exec():
            self.load_items()

    def fetch_items(self, *, search: str | None):
        tickets = self.db.get_user_tickets(self.user.id)
        status_value = self._status_name
        normalized = (search or "").strip().lower()

        filtered: list[TicketDTO] = []
        for ticket in tickets:
            if status_value and ticket.status_name != status_value:
                continue

            if normalized:
                haystack = " ".join(
                    [
                        str(ticket.id),
                        ticket.org_tech_type or "",
                        ticket.org_tech_model or "",
                        ticket.status_name or "",
                    ]
                ).lower()
                if normalized not in haystack:
                    continue

            filtered.append(ticket)

        return self._sort_tickets(filtered, self._sort_mode)

    def create_card_widget(self, item: TicketDTO):
        card = TicketCard(
            ticket_id=item.id,
            org_type=item.org_tech_type,
            model=item.org_tech_model,
            status=item.status_name,
            created_at=item.created_at,
            updated_at=item.updated_at,
            parent=self.container,
        )
        card.ticket_clicked.connect(self.ticket_selected.emit)
        return card

    def load_tickets(self) -> None:
        self.load_items()

    def _sort_tickets(self, tickets: list[TicketDTO], mode: str | None) -> list[TicketDTO]:
        if not tickets:
            return []

        if mode == "created_asc":
            return sorted(
                tickets,
                key=lambda t: (t.created_at or datetime.min, t.id),
            )
        if mode == "id_asc":
            return sorted(tickets, key=lambda t: t.id)
        if mode == "id_desc":
            return sorted(tickets, key=lambda t: t.id, reverse=True)
        if mode == "type_asc":
            return sorted(
                tickets,
                key=lambda t: (t.org_tech_type or "", t.id),
            )
        if mode == "type_desc":
            return sorted(
                tickets,
                key=lambda t: (t.org_tech_type or "", t.id),
                reverse=True,
            )
        if mode == "model_asc":
            return sorted(
                tickets,
                key=lambda t: (t.org_tech_model or "", t.id),
            )
        if mode == "model_desc":
            return sorted(
                tickets,
                key=lambda t: (t.org_tech_model or "", t.id),
                reverse=True,
            )

        # По умолчанию — сначала новые
        return sorted(
            tickets,
            key=lambda t: (t.created_at or datetime.min, t.id),
            reverse=True,
        )
