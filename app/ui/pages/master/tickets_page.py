from __future__ import annotations

from PyQt6.QtWidgets import QWidget

from app.DTO.user import UserDTO
from app.database.database import Database
from app.ui.componets.master.ticket_card import MasterTicketCard
from app.ui.forms.master.ticket_filters_dialog import MasterTicketFiltersDialog
from app.ui.pages.base.ticket_list_page_base import TicketListPageBase


class MasterTicketsPage(TicketListPageBase):

    def __init__(self, user: UserDTO, db: Database, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db

        self._status_name: str | None = None
        self._priority_name: str | None = None
        self._only_overdue: bool = False

        self.load_items()

    def get_title_html(self) -> str:
        return "<h2>Мои заявки</h2>"

    def get_search_placeholder(self) -> str:
        return "Поиск по ID, клиенту или телефону"

    def open_filters(self) -> None:
        dialog = MasterTicketFiltersDialog(
            self.db,
            self,
            status_name=self._status_name,
            priority_name=self._priority_name,
            only_overdue=self._only_overdue,
        )
        if dialog.exec():
            self._status_name, self._priority_name, self._only_overdue = dialog.get_values()
            self.load_items()

    def fetch_items(self, *, search: str | None):
        status_name = self._status_name
        priority_name = self._priority_name
        only_overdue = self._only_overdue

        return self.db.get_master_ticket_list(
            master_id=self.user.id,
            search=search,
            status_name=status_name,
            priority_name=priority_name,
            only_overdue=only_overdue,
        )

    def create_card_widget(self, item):
        card = MasterTicketCard(item, self.container)
        card.clicked.connect(self.ticket_selected.emit)
        return card

    def load_tickets(self) -> None:
        self.load_items()
