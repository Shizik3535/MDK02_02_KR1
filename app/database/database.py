from pathlib import Path
from pymysql.connections import Connection
import pymysql
import hashlib
from datetime import datetime

from app.core.config import AppConfig
from app.DTO.user import UserDTO
from app.DTO.ticket import (
    TicketDTO,
    OperatorTicketDTO,
    TicketHistoryDTO,
    TicketCommentDTO,
    TicketCommentAttachmentDTO,
)
from app.DTO.notification import NotificationDTO


class Database:
    def __init__(self, config: AppConfig | None = None) -> None:
        self._config = config or AppConfig()
        self._connection: Connection | None = None

    def connect(self) -> Connection:
        if self._connection is not None and self._connection.open:
            return self._connection

        db_cfg = self._config.db

        if not db_cfg.user:
            raise RuntimeError("Не указан пользователь БД (db.user) в конфигурации")

        self._connection = pymysql.connect(
            host=db_cfg.host,
            port=db_cfg.port,
            user=db_cfg.user,
            password=db_cfg.password,
            database=db_cfg.name,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
        )
        return self._connection

    @property
    def connection(self) -> Connection:
        return self.connect()

    def close(self) -> None:
        if self._connection is not None and self._connection.open:
            self._connection.close()
            self._connection = None

    def init_schema(self, ddl_path: str | None = None) -> None:
        if ddl_path is not None:
            path = Path(ddl_path)
        else:
            path = Path(__file__).with_name("DDL.sql")

        if not path.exists():
            raise FileNotFoundError(f"Файл со схемой БД не найден: {path}")

        sql_text = path.read_text(encoding="utf-8")

        conn = self.connection
        with conn.cursor() as cursor:
            statements = [s.strip() for s in sql_text.split(";") if s.strip()]
            for stmt in statements:
                cursor.execute(stmt)

    def _get_ticket_participant_ids(self, ticket_id: int) -> tuple[int | None, int | None, int | None]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT user_id, operator_id, master_id
                    FROM Tickets
                    WHERE id = %s
                    LIMIT 1
                """,
                (ticket_id,),
            )

            row = cursor.fetchone()

        if not row:
            return None, None, None

        return row.get("user_id"), row.get("operator_id"), row.get("master_id")

    def _notify_users(self, *, ticket_id: int, user_ids: list[int], message: str) -> None:
        if not user_ids:
            return

        conn = self.connection
        with conn.cursor() as cursor:
            for uid in user_ids:
                cursor.execute(
                    """
                        INSERT INTO Notification (ticket_id, user_id, message, is_read)
                        VALUES (%s, %s, %s, %s)
                    """,
                    (ticket_id, uid, message, False),
                )

    def _log_ticket_action(
        self,
        *,
        ticket_id: int,
        action: str,
        actor_id: int,
        cursor=None,
    ) -> None:
        if cursor is not None:
            cursor.execute(
                """
                    INSERT INTO TicketLogs (ticket_id, action, user_id)
                    VALUES (%s, %s, %s)
                """,
                (ticket_id, action, actor_id),
            )
            return

        conn = self.connection
        with conn.cursor() as cur:
            cur.execute(
                """
                    INSERT INTO TicketLogs (ticket_id, action, user_id)
                    VALUES (%s, %s, %s)
                """,
                (ticket_id, action, actor_id),
            )

    def _notify_ticket_participants(
        self,
        *,
        ticket_id: int,
        message: str,
        exclude_user_id: int | None = None,
    ) -> None:
        client_id, operator_id, master_id = self._get_ticket_participant_ids(ticket_id)
        recipients = [
            uid
            for uid in [client_id, operator_id, master_id]
            if isinstance(uid, int) and (exclude_user_id is None or uid != exclude_user_id)
        ]
        self._notify_users(ticket_id=ticket_id, user_ids=recipients, message=message)

    def authenticate(self, username: str, password: str) -> UserDTO | None:
        password_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()

        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT 
                        u.id, u.username, u.first_name, u.last_name, u.patronymic, u.phone, u.role_id, r.name as role_name
                    FROM Users u
                    JOIN Roles r ON u.role_id = r.id
                    WHERE u.username = %s AND u.password_hash = %s 
                    LIMIT 1
                """,
                (username, password_hash),
            )
            row = cursor.fetchone()

        if row is None:
            return None

        return UserDTO(
            id=row["id"],
            username=row["username"],
            first_name=row["first_name"],
            last_name=row["last_name"],
            patronymic=row["patronymic"],
            phone=row["phone"],
            role_id=row["role_id"],
            role_name=row["role_name"],
        )

    def get_ticket_status_id(self, status_name: str) -> int | None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM TicketStatus WHERE name = %s LIMIT 1",
                (status_name,),
            )
            row = cursor.fetchone()

        if row:
            return row["id"]
        return None

    def get_ticket_priority_id(self, priority_name: str) -> int | None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM TicketPriority WHERE name = %s LIMIT 1",
                (priority_name,),
            )
            row = cursor.fetchone()

        if row:
            return row["id"]
        return None

    def get_ticket_type_id(self, ticket_type_name: str) -> int | None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM TicketTypes WHERE name = %s LIMIT 1",
                (ticket_type_name,),
            )
            row = cursor.fetchone()

        if row:
            return row["id"]
        return None

    def create_ticket(
        self,
        *,
        user_id: int,
        org_tech_type: str,
        org_tech_model: str,
        description: str | None = None,
        status_name: str = "Новая заявка",
        notification_message: str | None = None,
    ) -> int:
        status_id = self.get_ticket_status_id(status_name)

        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    INSERT INTO Tickets (org_tech_type, org_tech_model, description, priority_id, status_id, user_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (org_tech_type, org_tech_model, description, None, status_id, user_id),
            )
            ticket_id = cursor.lastrowid

            try:
                self._log_ticket_action(ticket_id=ticket_id, action="Создание заявки", actor_id=user_id, cursor=cursor)
            except Exception:
                pass

            try:
                cursor.execute(
                    """
                        INSERT INTO Notification (ticket_id, user_id, message, is_read)
                        VALUES (%s, %s, %s, %s)
                    """,
                    (
                        ticket_id,
                        user_id,
                        notification_message
                        or f"Создана новая заявка #{ticket_id}",
                        False,
                    ),
                )
            except Exception:
                pass

        return ticket_id

    def get_operator_ticket_edit_data(self, ticket_id: int) -> dict | None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        t.description,
                        t.user_id,
                        t.operator_id,
                        t.master_id,
                        t.due_at,
                        COALESCE(ts.name, '-') AS status_name,
                        tp.name AS priority_name,
                        tt.name AS ticket_type_name
                    FROM Tickets t
                    LEFT JOIN TicketStatus ts ON ts.id = t.status_id
                    LEFT JOIN TicketPriority tp ON tp.id = t.priority_id
                    LEFT JOIN TicketTypes tt ON tt.id = t.ticket_type_id
                    WHERE t.id = %s
                    LIMIT 1
                """,
                (ticket_id,),
            )
            return cursor.fetchone()

    def update_ticket_full(
        self,
        *,
        ticket_id: int,
        client_id: int,
        org_tech_type: str,
        org_tech_model: str,
        description: str | None,
        status_name: str,
        priority_name: str | None,
        ticket_type_name: str | None,
        operator_id: int | None,
        master_id: int | None,
        due_at: datetime | None,
        actor_id: int,
    ) -> None:
        status_id = self.get_ticket_status_id(status_name)
        if status_id is None:
            raise ValueError(f"Неизвестный статус: {status_name}")

        priority_id = None
        if priority_name:
            priority_id = self.get_ticket_priority_id(priority_name)
            if priority_id is None:
                raise ValueError(f"Неизвестный приоритет: {priority_name}")

        ticket_type_id = None
        if ticket_type_name:
            ticket_type_id = self.get_ticket_type_id(ticket_type_name)
            if ticket_type_id is None:
                raise ValueError(f"Неизвестный тип заявки: {ticket_type_name}")

        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    UPDATE Tickets
                    SET org_tech_type = %s,
                        org_tech_model = %s,
                        description = %s,
                        priority_id = %s,
                        status_id = %s,
                        ticket_type_id = %s,
                        user_id = %s,
                        operator_id = %s,
                        master_id = %s,
                        due_at = %s
                    WHERE id = %s
                """,
                (
                    org_tech_type,
                    org_tech_model,
                    description,
                    priority_id,
                    status_id,
                    ticket_type_id,
                    client_id,
                    operator_id,
                    master_id,
                    due_at,
                    ticket_id,
                ),
            )

            self._log_ticket_action(
                ticket_id=ticket_id,
                action="Редактирование заявки оператором",
                actor_id=actor_id,
                cursor=cursor,
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Обновлена заявка #{ticket_id}",
            exclude_user_id=actor_id,
        )

    def create_ticket_full(
        self,
        *,
        client_id: int,
        org_tech_type: str,
        org_tech_model: str,
        description: str | None,
        status_name: str,
        priority_name: str | None,
        ticket_type_name: str | None,
        operator_id: int | None,
        master_id: int | None,
        due_at: datetime | None = None,
        notification_message: str | None = None,
        actor_id: int | None = None,
    ) -> int:
        status_id = self.get_ticket_status_id(status_name)
        if status_id is None:
            raise ValueError(f"Неизвестный статус: {status_name}")

        priority_id = None
        if priority_name:
            priority_id = self.get_ticket_priority_id(priority_name)
            if priority_id is None:
                raise ValueError(f"Неизвестный приоритет: {priority_name}")

        ticket_type_id = None
        if ticket_type_name:
            ticket_type_id = self.get_ticket_type_id(ticket_type_name)
            if ticket_type_id is None:
                raise ValueError(f"Неизвестный тип заявки: {ticket_type_name}")

        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    INSERT INTO Tickets (
                        org_tech_type,
                        org_tech_model,
                        description,
                        priority_id,
                        status_id,
                        ticket_type_id,
                        user_id,
                        operator_id,
                        master_id,
                        due_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    org_tech_type,
                    org_tech_model,
                    description,
                    priority_id,
                    status_id,
                    ticket_type_id,
                    client_id,
                    operator_id,
                    master_id,
                    due_at,
                ),
            )
            ticket_id = cursor.lastrowid

            self._log_ticket_action(
                ticket_id=ticket_id,
                action="Создание заявки оператором",
                actor_id=actor_id or operator_id or client_id,
                cursor=cursor,
            )

            cursor.execute(
                """
                    INSERT INTO Notification (ticket_id, user_id, message, is_read)
                    VALUES (%s, %s, %s, %s)
                """,
                (
                    ticket_id,
                    client_id,
                    notification_message or f"Создана новая заявка #{ticket_id}",
                    False,
                ),
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Создана заявка #{ticket_id}",
            exclude_user_id=actor_id or operator_id or client_id,
        )

        return ticket_id

    def get_users_by_role(self, role_name: str) -> list[UserDTO]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT u.id, u.username, u.first_name, u.last_name, u.patronymic, u.phone, u.role_id, r.name AS role_name
                    FROM Users u
                    JOIN Roles r ON r.id = u.role_id
                    WHERE r.name = %s
                    ORDER BY u.last_name, u.first_name
                """,
                (role_name,),
            )
            rows = cursor.fetchall()

        return [
            UserDTO(
                id=row["id"],
                username=row["username"],
                first_name=row["first_name"],
                last_name=row["last_name"],
                patronymic=row["patronymic"],
                phone=row["phone"],
                role_id=row["role_id"],
                role_name=row["role_name"],
            )
            for row in rows
        ]

    def get_all_roles(self) -> list[dict]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, name FROM Roles ORDER BY name ASC")
            return cursor.fetchall()

    def get_all_users(self) -> list[UserDTO]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT u.id, u.username, u.first_name, u.last_name, u.patronymic, u.phone, u.role_id, r.name AS role_name
                    FROM Users u
                    LEFT JOIN Roles r ON r.id = u.role_id
                    ORDER BY u.last_name, u.first_name, u.id
                """
            )
            rows = cursor.fetchall()

        return [
            UserDTO(
                id=row["id"],
                username=row["username"],
                first_name=row["first_name"],
                last_name=row["last_name"],
                patronymic=row["patronymic"],
                phone=row["phone"],
                role_id=row.get("role_id") or 0,
                role_name=row.get("role_name") or "-",
            )
            for row in rows
        ]

    def create_user(
        self,
        *,
        username: str,
        password: str,
        first_name: str,
        last_name: str,
        patronymic: str,
        phone: str,
        role_id: int | None,
    ) -> int:
        password_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    INSERT INTO Users (username, password_hash, first_name, last_name, patronymic, phone, role_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (username, password_hash, first_name, last_name, patronymic, phone, role_id),
            )
            return cursor.lastrowid

    def update_user(
        self,
        *,
        user_id: int,
        username: str,
        first_name: str,
        last_name: str,
        patronymic: str,
        phone: str,
        role_id: int | None,
        new_password: str | None = None,
    ) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            if new_password:
                password_hash = hashlib.sha256(new_password.encode("utf-8")).hexdigest()
                cursor.execute(
                    """
                        UPDATE Users
                        SET username=%s, password_hash=%s, first_name=%s, last_name=%s, patronymic=%s, phone=%s, role_id=%s
                        WHERE id=%s
                    """,
                    (username, password_hash, first_name, last_name, patronymic, phone, role_id, user_id),
                )
            else:
                cursor.execute(
                    """
                        UPDATE Users
                        SET username=%s, first_name=%s, last_name=%s, patronymic=%s, phone=%s, role_id=%s
                        WHERE id=%s
                    """,
                    (username, first_name, last_name, patronymic, phone, role_id, user_id),
                )

    def delete_user(self, user_id: int) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM Users WHERE id=%s", (user_id,))

    def get_admin_ticket_list(
        self,
        *,
        search: str | None = None,
        status_name: str | None = None,
        priority_name: str | None = None,
        client_id: int | None = None,
        operator_id: int | None = None,
        master_id: int | None = None,
        archive_mode: bool = False,
        only_overdue: bool = False,
    ) -> list[OperatorTicketDTO]:
        conn = self.connection
        with conn.cursor() as cursor:
            where = []
            params: list[object] = []

            if archive_mode:
                where.append("ts.name = %s")
                params.append("Архив")
            else:
                where.append("(ts.name IS NULL OR ts.name <> %s)")
                params.append("Архив")

            if status_name:
                where.append("ts.name = %s")
                params.append(status_name)

            if priority_name:
                where.append("tp.name = %s")
                params.append(priority_name)

            if client_id:
                where.append("t.user_id = %s")
                params.append(client_id)

            if operator_id is not None:
                if operator_id == 0:
                    where.append("t.operator_id IS NULL")
                else:
                    where.append("t.operator_id = %s")
                    params.append(operator_id)

            if master_id is not None:
                if master_id == 0:
                    where.append("t.master_id IS NULL")
                else:
                    where.append("t.master_id = %s")
                    params.append(master_id)

            if only_overdue:
                where.append("t.due_at IS NOT NULL AND t.due_at < NOW()")

            if search:
                text = f"%{search.strip()}%"
                where.append(
                    "(CAST(t.id AS CHAR) LIKE %s OR uc.phone LIKE %s OR CONCAT_WS(' ', uc.last_name, uc.first_name, uc.patronymic) LIKE %s)"
                )
                params.extend([text, text, text])

            where_sql = "WHERE " + " AND ".join(where) if where else ""
            cursor.execute(
                f"""
                    SELECT
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        COALESCE(ts.name, '-') AS status_name,
                        tp.name AS priority_name,
                        t.user_id AS client_id,
                        CONCAT_WS(' ', uc.last_name, uc.first_name, uc.patronymic) AS client_full_name,
                        uc.phone AS client_phone,
                        t.master_id AS master_id,
                        CONCAT_WS(' ', um.last_name, um.first_name, um.patronymic) AS master_full_name,
                        t.operator_id AS operator_id,
                        CONCAT_WS(' ', uo.last_name, uo.first_name, uo.patronymic) AS operator_full_name,
                        MIN(l.created_at) AS created_at,
                        t.due_at AS due_at
                    FROM Tickets t
                    LEFT JOIN TicketStatus ts ON ts.id = t.status_id
                    LEFT JOIN TicketPriority tp ON tp.id = t.priority_id
                    LEFT JOIN Users uc ON uc.id = t.user_id
                    LEFT JOIN Users um ON um.id = t.master_id
                    LEFT JOIN Users uo ON uo.id = t.operator_id
                    LEFT JOIN TicketLogs l ON l.ticket_id = t.id
                    {where_sql}
                    GROUP BY
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        status_name,
                        priority_name,
                        client_id,
                        client_full_name,
                        client_phone,
                        master_id,
                        master_full_name,
                        operator_id,
                        operator_full_name
                    ORDER BY created_at DESC, t.id DESC
                """,
                params,
            )
            rows = cursor.fetchall()

        return [
            OperatorTicketDTO(
                id=row["id"],
                org_tech_type=row["org_tech_type"],
                org_tech_model=row["org_tech_model"],
                status_name=row["status_name"],
                priority_name=row.get("priority_name"),
                client_id=row.get("client_id"),
                client_full_name=row.get("client_full_name", "-"),
                client_phone=row.get("client_phone", "-"),
                master_id=row.get("master_id"),
                master_full_name=row.get("master_full_name"),
                operator_id=row.get("operator_id"),
                operator_full_name=row.get("operator_full_name"),
                created_at=row["created_at"],
                due_at=row.get("due_at"),
            )
            for row in rows
        ]

    def add_ticket_status(self, name: str) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO TicketStatus (name) VALUES (%s)", (name,))

    def delete_ticket_status(self, name: str) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM TicketStatus WHERE name=%s", (name,))

    def add_ticket_priority(self, name: str) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO TicketPriority (name) VALUES (%s)", (name,))

    def delete_ticket_priority(self, name: str) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM TicketPriority WHERE name=%s", (name,))

    def add_ticket_type(self, name: str) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO TicketTypes (name) VALUES (%s)", (name,))

    def delete_ticket_type(self, name: str) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM TicketTypes WHERE name=%s", (name,))

    def get_all_repair_parts(self) -> list[dict]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, name, price FROM TicketRepairParts ORDER BY name ASC")
            return cursor.fetchall()

    def add_repair_part(self, *, name: str, price: float) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO TicketRepairParts (name, price) VALUES (%s, %s)",
                (name, price),
            )

    def delete_repair_part(self, part_id: int) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM TicketRepairParts WHERE id=%s", (part_id,))

    def find_duplicate_tickets(self) -> list[dict]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT
                        t.user_id,
                        CONCAT_WS(' ', u.last_name, u.first_name, u.patronymic) AS client_full_name,
                        u.phone AS client_phone,
                        t.org_tech_type,
                        t.org_tech_model,
                        COUNT(*) AS cnt
                    FROM Tickets t
                    LEFT JOIN Users u ON u.id = t.user_id
                    GROUP BY t.user_id, client_full_name, client_phone, t.org_tech_type, t.org_tech_model
                    HAVING cnt > 1
                    ORDER BY cnt DESC
                """
            )
            return cursor.fetchall()

    def get_ticket_ids_by_signature(self, *, user_id: int, org_tech_type: str, org_tech_model: str) -> list[int]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT id
                    FROM Tickets
                    WHERE user_id=%s AND org_tech_type=%s AND org_tech_model=%s
                    ORDER BY id DESC
                """,
                (user_id, org_tech_type, org_tech_model),
            )
            rows = cursor.fetchall()
        return [int(r["id"]) for r in rows]

    def get_mtr_summary(self) -> list[dict]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT part_name, SUM(quantity) AS total_qty
                    FROM TicketPartRequests
                    GROUP BY part_name
                    ORDER BY total_qty DESC, part_name ASC
                """
            )
            return cursor.fetchall()

    def get_work_reports_summary(self) -> list[dict]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT created_by, COUNT(*) AS reports_count, SUM(COALESCE(time_spent_minutes, 0)) AS total_minutes
                    FROM TicketWorkReports
                    GROUP BY created_by
                    ORDER BY reports_count DESC
                """
            )
            return cursor.fetchall()

    def get_user_tickets(self, user_id: int) -> list[TicketDTO]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        COALESCE(s.name, "-") AS status_name,
                        MIN(l.created_at) AS created_at,
                        MAX(l.created_at) AS updated_at
                    FROM Tickets t
                    LEFT JOIN TicketStatus s ON t.status_id = s.id
                    LEFT JOIN TicketLogs l ON l.ticket_id = t.id
                    WHERE t.user_id = %s
                    GROUP BY
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        status_name
                    ORDER BY t.id DESC
                """,
                (user_id,),
            )
            rows = cursor.fetchall()

        tickets: list[TicketDTO] = []
        for row in rows:
            tickets.append(
                TicketDTO(
                    id=row["id"],
                    org_tech_type=row["org_tech_type"],
                    org_tech_model=row["org_tech_model"],
                    status_name=row["status_name"],
                    created_at=row.get("created_at"),
                    updated_at=row.get("updated_at"),
                )
            )
        return tickets

    def get_ticket_details(self, ticket_id: int) -> dict | None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        t.description,
                        t.due_at,
                        COALESCE(s.name, "-") AS status_name
                    FROM Tickets t
                    LEFT JOIN TicketStatus s ON t.status_id = s.id
                    WHERE t.id = %s
                    LIMIT 1
                """,
                (ticket_id,),
            )
            return cursor.fetchone()

    def get_operator_ticket_list(
        self,
        *,
        search: str | None = None,
        status_name: str | None = None,
        priority_name: str | None = None,
        client_id: int | None = None,
        master_id: int | None = None,
        archive_mode: bool = False,
        only_overdue: bool = False,
    ) -> list[OperatorTicketDTO]:
        conn = self.connection
        with conn.cursor() as cursor:
            where = []
            params: list[object] = []

            if archive_mode:
                where.append("ts.name = %s")
                params.append("Архив")
            else:
                where.append("(ts.name IS NULL OR ts.name <> %s)")
                params.append("Архив")

            if status_name:
                where.append("ts.name = %s")
                params.append(status_name)

            if priority_name:
                where.append("tp.name = %s")
                params.append(priority_name)

            if client_id:
                where.append("t.user_id = %s")
                params.append(client_id)

            if master_id is not None:
                if master_id == 0:
                    where.append("t.master_id IS NULL")
                else:
                    where.append("t.master_id = %s")
                    params.append(master_id)

            if only_overdue:
                where.append("t.due_at IS NOT NULL AND t.due_at < NOW()")

            if search:
                text = f"%{search.strip()}%"
                where.append(
                    "(CAST(t.id AS CHAR) LIKE %s OR uc.phone LIKE %s OR CONCAT_WS(' ', uc.last_name, uc.first_name, uc.patronymic) LIKE %s)"
                )
                params.extend([text, text, text])

            where_sql = "WHERE " + " AND ".join(where) if where else ""
            cursor.execute(
                f"""
                    SELECT
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        COALESCE(ts.name, '-') AS status_name,
                        tp.name AS priority_name,
                        t.user_id AS client_id,
                        CONCAT_WS(' ', uc.last_name, uc.first_name, uc.patronymic) AS client_full_name,
                        uc.phone AS client_phone,
                        t.master_id AS master_id,
                        CONCAT_WS(' ', um.last_name, um.first_name, um.patronymic) AS master_full_name,
                        t.operator_id AS operator_id,
                        CONCAT_WS(' ', uo.last_name, uo.first_name, uo.patronymic) AS operator_full_name,
                        MIN(l.created_at) AS created_at,
                        t.due_at AS due_at
                    FROM Tickets t
                    LEFT JOIN TicketStatus ts ON ts.id = t.status_id
                    LEFT JOIN TicketPriority tp ON tp.id = t.priority_id
                    LEFT JOIN Users uc ON uc.id = t.user_id
                    LEFT JOIN Users um ON um.id = t.master_id
                    LEFT JOIN Users uo ON uo.id = t.operator_id
                    LEFT JOIN TicketLogs l ON l.ticket_id = t.id
                    {where_sql}
                    GROUP BY
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        status_name,
                        priority_name,
                        client_id,
                        client_full_name,
                        client_phone,
                        master_id,
                        master_full_name,
                        operator_id,
                        operator_full_name
                    ORDER BY created_at DESC, t.id DESC
                """,
                params,
            )
            rows = cursor.fetchall()

        return [
            OperatorTicketDTO(
                id=row["id"],
                org_tech_type=row["org_tech_type"],
                org_tech_model=row["org_tech_model"],
                status_name=row["status_name"],
                priority_name=row.get("priority_name"),
                client_id=row.get("client_id"),
                client_full_name=row.get("client_full_name", "-"),
                client_phone=row.get("client_phone", "-"),
                master_id=row.get("master_id"),
                master_full_name=row.get("master_full_name"),
                operator_id=row.get("operator_id"),
                operator_full_name=row.get("operator_full_name"),
                created_at=row["created_at"],
                due_at=row.get("due_at"),
            )
            for row in rows
        ]

    def set_ticket_status(self, ticket_id: int, status_name: str, actor_id: int) -> None:
        status_id = self.get_ticket_status_id(status_name)
        if status_id is None:
            raise ValueError(f"Неизвестный статус: {status_name}")

        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE Tickets SET status_id = %s WHERE id = %s",
                (status_id, ticket_id),
            )
            self._log_ticket_action(
                ticket_id=ticket_id,
                action=f"Изменен статус: {status_name}",
                actor_id=actor_id,
                cursor=cursor,
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Изменен статус заявки #{ticket_id}: {status_name}",
            exclude_user_id=actor_id,
        )

    def set_ticket_priority(self, ticket_id: int, priority_name: str | None, actor_id: int) -> None:
        priority_id = None
        if priority_name:
            priority_id = self.get_ticket_priority_id(priority_name)
            if priority_id is None:
                raise ValueError(f"Неизвестный приоритет: {priority_name}")

        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE Tickets SET priority_id = %s WHERE id = %s",
                (priority_id, ticket_id),
            )
            self._log_ticket_action(
                ticket_id=ticket_id,
                action=f"Изменение приоритета на '{priority_name or 'Без приоритета'}'",
                actor_id=actor_id,
                cursor=cursor,
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Изменен приоритет заявки #{ticket_id}: {priority_name or 'Без приоритета'}",
            exclude_user_id=actor_id,
        )

    def set_ticket_type(self, ticket_id: int, ticket_type_name: str | None, actor_id: int) -> None:
        ticket_type_id = None
        if ticket_type_name:
            ticket_type_id = self.get_ticket_type_id(ticket_type_name)
            if ticket_type_id is None:
                raise ValueError(f"Неизвестный тип заявки: {ticket_type_name}")

        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE Tickets SET ticket_type_id = %s WHERE id = %s",
                (ticket_type_id, ticket_id),
            )
            self._log_ticket_action(
                ticket_id=ticket_id,
                action=f"Изменение типа на '{ticket_type_name or 'Не указан'}'",
                actor_id=actor_id,
                cursor=cursor,
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Изменен тип заявки #{ticket_id}: {ticket_type_name or 'Не указан'}",
            exclude_user_id=actor_id,
        )

    def assign_ticket_operator(self, ticket_id: int, operator_id: int, actor_id: int) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE Tickets SET operator_id = %s WHERE id = %s",
                (operator_id, ticket_id),
            )
            self._log_ticket_action(
                ticket_id=ticket_id,
                action=f"Назначен оператор #{operator_id}",
                actor_id=actor_id,
                cursor=cursor,
            )

        self._notify_users(
            ticket_id=ticket_id,
            user_ids=[operator_id],
            message=f"Вам назначена заявка #{ticket_id}",
        )
        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Назначен оператор по заявке #{ticket_id}",
            exclude_user_id=actor_id,
        )

    def assign_ticket_master(self, ticket_id: int, master_id: int, actor_id: int) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE Tickets SET master_id = %s WHERE id = %s",
                (master_id, ticket_id),
            )
            self._log_ticket_action(
                ticket_id=ticket_id,
                action=f"Назначен мастер #{master_id}",
                actor_id=actor_id,
                cursor=cursor,
            )

            cursor.execute(
                """
                    INSERT INTO Notification (ticket_id, user_id, message, is_read)
                    VALUES (%s, %s, %s, %s)
                """,
                (ticket_id, master_id, f"Вам назначена заявка #{ticket_id}", False),
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Назначен мастер по заявке #{ticket_id}",
            exclude_user_id=actor_id,
        )

    def get_master_ticket_list(
        self,
        *,
        master_id: int,
        search: str | None = None,
        status_name: str | None = None,
        priority_name: str | None = None,
        only_overdue: bool = False,
    ) -> list[OperatorTicketDTO]:
        conn = self.connection
        with conn.cursor() as cursor:
            where = ["t.master_id = %s"]
            params: list[object] = [master_id]

            if status_name:
                where.append("ts.name = %s")
                params.append(status_name)
            else:
                where.append("(ts.name IS NULL OR ts.name <> %s)")
                params.append("Архив")

            if priority_name:
                where.append("tp.name = %s")
                params.append(priority_name)

            if only_overdue:
                where.append("t.due_at IS NOT NULL AND t.due_at < NOW()")

            if search:
                text = f"%{search.strip()}%"
                where.append(
                    "(CAST(t.id AS CHAR) LIKE %s OR uc.phone LIKE %s OR CONCAT_WS(' ', uc.last_name, uc.first_name, uc.patronymic) LIKE %s)"
                )
                params.extend([text, text, text])

            where_sql = "WHERE " + " AND ".join(where)

            cursor.execute(
                f"""
                    SELECT
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        COALESCE(ts.name, '-') AS status_name,
                        tp.name AS priority_name,
                        t.user_id AS client_id,
                        CONCAT_WS(' ', uc.last_name, uc.first_name, uc.patronymic) AS client_full_name,
                        uc.phone AS client_phone,
                        t.master_id AS master_id,
                        CONCAT_WS(' ', um.last_name, um.first_name, um.patronymic) AS master_full_name,
                        t.operator_id AS operator_id,
                        CONCAT_WS(' ', uo.last_name, uo.first_name, uo.patronymic) AS operator_full_name,
                        MIN(l.created_at) AS created_at,
                        t.due_at AS due_at
                    FROM Tickets t
                    LEFT JOIN TicketStatus ts ON ts.id = t.status_id
                    LEFT JOIN TicketPriority tp ON tp.id = t.priority_id
                    LEFT JOIN Users uc ON uc.id = t.user_id
                    LEFT JOIN Users um ON um.id = t.master_id
                    LEFT JOIN Users uo ON uo.id = t.operator_id
                    LEFT JOIN TicketLogs l ON l.ticket_id = t.id
                    {where_sql}
                    GROUP BY
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        status_name,
                        priority_name,
                        client_id,
                        client_full_name,
                        client_phone,
                        master_id,
                        master_full_name,
                        operator_id,
                        operator_full_name
                    ORDER BY created_at DESC, t.id DESC
                """,
                params,
            )
            rows = cursor.fetchall()

        return [
            OperatorTicketDTO(
                id=row["id"],
                org_tech_type=row["org_tech_type"],
                org_tech_model=row["org_tech_model"],
                status_name=row["status_name"],
                priority_name=row.get("priority_name"),
                client_id=row.get("client_id"),
                client_full_name=row.get("client_full_name", "-"),
                client_phone=row.get("client_phone", "-"),
                master_id=row.get("master_id"),
                master_full_name=row.get("master_full_name"),
                operator_id=row.get("operator_id"),
                operator_full_name=row.get("operator_full_name"),
                created_at=row["created_at"],
                due_at=row.get("due_at"),
            )
            for row in rows
        ]

    def get_master_ticket_details(self, ticket_id: int) -> dict | None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT
                        t.id,
                        t.org_tech_type,
                        t.org_tech_model,
                        t.description,
                        t.due_at,
                        COALESCE(ts.name, '-') AS status_name,
                        tp.name AS priority_name,
                        CONCAT_WS(' ', uc.last_name, uc.first_name, uc.patronymic) AS client_full_name,
                        uc.phone AS client_phone,
                        CONCAT_WS(' ', uo.last_name, uo.first_name, uo.patronymic) AS operator_full_name
                    FROM Tickets t
                    LEFT JOIN TicketStatus ts ON ts.id = t.status_id
                    LEFT JOIN TicketPriority tp ON tp.id = t.priority_id
                    LEFT JOIN Users uc ON uc.id = t.user_id
                    LEFT JOIN Users uo ON uo.id = t.operator_id
                    WHERE t.id = %s
                    LIMIT 1
                """,
                (ticket_id,),
            )
            return cursor.fetchone()

    def add_ticket_part_request(
        self,
        *,
        ticket_id: int,
        part_name: str,
        quantity: int,
        created_by: int,
    ) -> int:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    INSERT INTO TicketPartRequests (ticket_id, part_name, quantity, created_by)
                    VALUES (%s, %s, %s, %s)
                """,
                (ticket_id, part_name, quantity, created_by),
            )
            request_id = cursor.lastrowid

            self._log_ticket_action(
                ticket_id=ticket_id,
                action=f"Запрос запчастей: {part_name} x{quantity}",
                actor_id=created_by,
                cursor=cursor,
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Добавлен запрос запчастей по заявке #{ticket_id}",
            exclude_user_id=created_by,
        )

        return request_id

    def get_ticket_part_requests(self, ticket_id: int) -> list[dict]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT id, ticket_id, part_name, quantity, created_by, created_at
                    FROM TicketPartRequests
                    WHERE ticket_id = %s
                    ORDER BY created_at DESC, id DESC
                """,
                (ticket_id,),
            )
            return cursor.fetchall()

    def add_ticket_work_report(
        self,
        *,
        ticket_id: int,
        description: str,
        time_spent_minutes: int | None,
        created_by: int,
    ) -> int:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    INSERT INTO TicketWorkReports (ticket_id, description, time_spent_minutes, created_by)
                    VALUES (%s, %s, %s, %s)
                """,
                (ticket_id, description, time_spent_minutes, created_by),
            )
            report_id = cursor.lastrowid

            self._log_ticket_action(
                ticket_id=ticket_id,
                action="Добавлен отчёт о работе",
                actor_id=created_by,
                cursor=cursor,
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Добавлен отчёт по заявке #{ticket_id}",
            exclude_user_id=created_by,
        )

        return report_id

    def get_ticket_work_reports(self, ticket_id: int) -> list[dict]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT id, ticket_id, description, time_spent_minutes, created_by, created_at
                    FROM TicketWorkReports
                    WHERE ticket_id = %s
                    ORDER BY created_at DESC, id DESC
                """,
                (ticket_id,),
            )
            return cursor.fetchall()

    def update_ticket(
        self,
        *,
        ticket_id: int,
        org_tech_type: str,
        org_tech_model: str,
        description: str | None,
        user_id: int,
    ) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    UPDATE Tickets
                    SET org_tech_type = %s,
                        org_tech_model = %s,
                        description = %s
                    WHERE id = %s
                """,
                (org_tech_type, org_tech_model, description, ticket_id),
            )

            self._log_ticket_action(
                ticket_id=ticket_id,
                action="Редактирование заявки",
                actor_id=user_id,
                cursor=cursor,
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Обновлена заявка #{ticket_id}",
            exclude_user_id=user_id,
        )

    def delete_ticket(self, ticket_id: int, user_id: int) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            self._log_ticket_action(
                ticket_id=ticket_id,
                action="Удаление заявки",
                actor_id=user_id,
                cursor=cursor,
            )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Заявка #{ticket_id} удалена",
            exclude_user_id=user_id,
        )

        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM Tickets WHERE id = %s", (ticket_id,))

    def get_ticket_history(self, ticket_id: int) -> list[TicketHistoryDTO]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT id, ticket_id, action, user_id, created_at
                    FROM TicketLogs
                    WHERE ticket_id = %s
                    ORDER BY created_at DESC, id DESC
                """,
                (ticket_id,),
            )
            rows = cursor.fetchall()

        return [
            TicketHistoryDTO(
                id=row["id"],
                ticket_id=row["ticket_id"],
                action=row["action"],
                user_id=row["user_id"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def add_ticket_comment(
        self,
        *,
        ticket_id: int,
        user_id: int,
        message: str,
        attachments: list[str] | None = None,
    ) -> TicketCommentDTO:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    INSERT INTO TicketComments (ticket_id, message, user_id)
                    VALUES (%s, %s, %s)
                """,
                (ticket_id, message, user_id),
            )
            comment_id = cursor.lastrowid

            attachment_dtos: list[TicketCommentAttachmentDTO] = []
            for path in attachments or []:
                cursor.execute(
                    """
                        INSERT INTO TicketCommentsAttachments (comment_id, file_path)
                        VALUES (%s, %s)
                    """,
                    (comment_id, path),
                )
                attachment_dtos.append(
                    TicketCommentAttachmentDTO(
                        id=cursor.lastrowid,
                        comment_id=comment_id,
                        file_path=path,
                        created_at=datetime.now(),
                    )
                )

            self._log_ticket_action(
                ticket_id=ticket_id,
                action="Комментарий",
                actor_id=user_id,
                cursor=cursor,
            )

        comment = TicketCommentDTO(
            id=comment_id,
            ticket_id=ticket_id,
            user_id=user_id,
            message=message,
            created_at=datetime.now(),
            attachments=attachment_dtos,
        )

        self._notify_ticket_participants(
            ticket_id=ticket_id,
            message=f"Новое сообщение по заявке #{ticket_id}",
            exclude_user_id=user_id,
        )

        return comment

    def get_ticket_comments(self, ticket_id: int) -> list[TicketCommentDTO]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT id, ticket_id, user_id, message, created_at
                    FROM TicketComments
                    WHERE ticket_id = %s
                    ORDER BY created_at ASC, id ASC
                """,
                (ticket_id,),
            )
            comment_rows = cursor.fetchall()

            cursor.execute(
                """
                    SELECT id, comment_id, file_path, created_at
                    FROM TicketCommentsAttachments
                    WHERE comment_id IN (
                        SELECT id FROM TicketComments WHERE ticket_id = %s
                    )
                """,
                (ticket_id,),
            )
            attachment_rows = cursor.fetchall()

        attachments_by_comment: dict[int, list[TicketCommentAttachmentDTO]] = {}
        for row in attachment_rows:
            dto = TicketCommentAttachmentDTO(
                id=row["id"],
                comment_id=row["comment_id"],
                file_path=row["file_path"],
                created_at=row["created_at"],
            )
            attachments_by_comment.setdefault(dto.comment_id, []).append(dto)

        comments: list[TicketCommentDTO] = []
        for row in comment_rows:
            comments.append(
                TicketCommentDTO(
                    id=row["id"],
                    ticket_id=row["ticket_id"],
                    user_id=row["user_id"],
                    message=row["message"],
                    created_at=row["created_at"],
                    attachments=attachments_by_comment.get(row["id"], []),
                )
            )

        return comments

    def get_all_ticket_statuses(self) -> list[str]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT name FROM TicketStatus ORDER BY name ASC",
            )
            rows = cursor.fetchall()

        return [row["name"] for row in rows if row.get("name")]
    
    def get_all_ticket_priorities(self) -> list[str]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT name FROM TicketPriority ORDER BY name ASC",
            )
            rows = cursor.fetchall()

        return [row["name"] for row in rows if row.get("name")]

    def get_all_ticket_types(self) -> list[str]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT name FROM TicketTypes ORDER BY name ASC",
            )
            rows = cursor.fetchall()

        return [row["name"] for row in rows if row.get("name")]

    def get_user_notifications(self, user_id: int) -> list[NotificationDTO]:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT id, ticket_id, message, user_id, is_read, created_at
                    FROM Notification
                    WHERE user_id = %s
                    ORDER BY created_at DESC, id DESC
                """,
                (user_id,),
            )
            rows = cursor.fetchall()

        return [
            NotificationDTO(
                id=row["id"],
                ticket_id=row["ticket_id"],
                message=row["message"],
                user_id=row["user_id"],
                is_read=bool(row["is_read"]),
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def mark_notification_read(self, notification_id: int) -> None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE Notification SET is_read = TRUE WHERE id = %s",
                (notification_id,),
            )

    def get_user_by_username(self, username: str) -> UserDTO | None:
        conn = self.connection
        with conn.cursor() as cursor:
            cursor.execute(
                """
                    SELECT 
                        u.id, u.username, u.first_name, u.last_name, u.patronymic, u.phone, u.role_id, r.name as role_name
                    FROM Users u
                    JOIN Roles r ON u.role_id = r.id
                    WHERE u.username = %s
                    LIMIT 1
                """,
                (username,),
            )
            row = cursor.fetchone()

        if row is None:
            return None

        return UserDTO(
            id=row["id"],
            username=row["username"],
            first_name=row["first_name"],
            last_name=row["last_name"],
            patronymic=row["patronymic"],
            phone=row["phone"],
            role_id=row["role_id"],
            role_name=row["role_name"],
        )

    def init_data(self, dml_path: str | None = None) -> None:
        if dml_path is not None:
            path = Path(dml_path)
        else:
            path = Path(__file__).with_name("DML.sql")
            
        if not path.exists():
            raise FileNotFoundError(f"Файл с данными БД не найден: {path}")

        sql_text = path.read_text(encoding="utf-8")

        conn = self.connection
        with conn.cursor() as cursor:
            statements = [s.strip() for s in sql_text.split(";") if s.strip()]
            for stmt in statements:
                cursor.execute(stmt)

