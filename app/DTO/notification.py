from dataclasses import dataclass
from datetime import datetime


@dataclass
class NotificationDTO:
    id: int
    ticket_id: int
    user_id: int
    message: str
    is_read: bool
    created_at: datetime