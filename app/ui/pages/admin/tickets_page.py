from __future__ import annotations

from PyQt6.QtWidgets import QWidget

from app.DTO.user import UserDTO
from app.database.database import Database
from app.ui.componets.operator.ticket_card import OperatorTicketCard
from app.ui.forms.admin.ticket_filters_dialog import AdminTicketFiltersDialog
from app.ui.pages.base.ticket_list_page_base import TicketListPageBase


class AdminTicketsPage(TicketListPageBase):

    def __init__(self, user: UserDTO, db: Database, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db

        self._status_name: str | None = None
        self._priority_name: str | None = None
        self._client_id: int | None = None
        self._operator_id: int | None = None
        self._master_id: int | None = None
        self._archive_mode: bool = False
        self._only_overdue: bool = False

        self.load_items()

    def get_title_html(self) -> str:
        return "<h2>Все заявки (админ)</h2>"

    def get_search_placeholder(self) -> str:
        return "Поиск по ID, клиенту или телефону"

    def open_filters(self) -> None:
        dialog = AdminTicketFiltersDialog(
            self.db,
            self,
            status_name=self._status_name,
            priority_name=self._priority_name,
            client_id=self._client_id,
            operator_id=self._operator_id,
            master_id=self._master_id,
            archive_mode=self._archive_mode,
            only_overdue=self._only_overdue,
        )
        if dialog.exec():
            (
                self._status_name,
                self._priority_name,
                self._client_id,
                self._operator_id,
                self._master_id,
                self._archive_mode,
                self._only_overdue,
            ) = dialog.get_values()
            self.load_items()

    def fetch_items(self, *, search: str | None):
        status_name = self._status_name
        priority_name = self._priority_name
        client_id = self._client_id
        operator_id = self._operator_id
        master_id = self._master_id
        archive_mode = self._archive_mode
        only_overdue = self._only_overdue

        return self.db.get_admin_ticket_list(
            search=search,
            status_name=status_name,
            priority_name=priority_name,
            client_id=client_id,
            operator_id=operator_id,
            master_id=master_id,
            archive_mode=archive_mode,
            only_overdue=only_overdue,
        )

    def create_card_widget(self, item):
        card = OperatorTicketCard(item, self.container)
        card.clicked.connect(self.ticket_selected.emit)
        return card

    def load_tickets(self) -> None:
        self.load_items()
