from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFrame

from app.DTO.ticket import OperatorTicketDTO
from app.ui.componets.shared.extended_ticket_card import ExtendedTicketCard


class OperatorTicketCard(ExtendedTicketCard):
    clicked = pyqtSignal(int)

    def __init__(self, ticket: OperatorTicketDTO, parent: QFrame | None = None) -> None:
        super().__init__(ticket, parent, show_master=True)
