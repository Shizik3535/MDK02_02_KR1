from __future__ import annotations

from datetime import datetime

from PyQt6.QtWidgets import QWidget

from app.ui.componets.shared.basic_ticket_card import BasicTicketCard


class TicketCard(BasicTicketCard):
    """Карточка одной заявки пользователя для отображения в списке."""

    def __init__(
        self,
        ticket_id: int,
        org_type: str,
        model: str,
        status: str,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            ticket_id=ticket_id,
            org_type=org_type,
            model=model,
            status=status,
            created_at=created_at,
            updated_at=updated_at,
            parent=parent,
        )


