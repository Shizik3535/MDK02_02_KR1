from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class TicketDTO:
    id: int
    org_tech_type: str
    org_tech_model: str
    status_name: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class OperatorTicketDTO:
    id: int
    org_tech_type: str
    org_tech_model: str
    status_name: str
    priority_name: str | None
    client_id: int
    client_full_name: str
    client_phone: str
    master_id: int | None
    master_full_name: str | None
    operator_id: int | None
    operator_full_name: str | None
    created_at: datetime
    due_at: datetime | None = None


@dataclass
class TicketHistoryDTO:
    id: int
    ticket_id: int
    action: int
    user_id: int
    created_at: datetime


@dataclass
class TicketCommentDTO:
    id: int
    ticket_id: int
    user_id: int
    message: str
    created_at: datetime
    attachments: list["TicketCommentAttachmentDTO"] = field(default_factory=list)


@dataclass
class TicketCommentAttachmentDTO:
    id: int
    comment_id: int
    file_path: str
    created_at: datetime

