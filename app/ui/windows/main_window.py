from PyQt6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget
from PyQt6.QtCore import Qt
from dataclasses import dataclass
from typing import Callable

from app.database.database import Database
from app.DTO.user import UserDTO
from app.ui.componets.sidebar import Sidebar
from app.core.config import app_config
from app.ui.pages.client.tickets_page import UserTicketsPage
from app.ui.pages.client.detail_ticket import DetailTicketPage
from app.ui.pages.notifications_page import NotificationsPage
from app.ui.pages.operator.tickets_page import OperatorTicketsPage
from app.ui.pages.operator.detail_ticket import OperatorTicketDetailPage
from app.ui.pages.master.tickets_page import MasterTicketsPage
from app.ui.pages.master.detail_ticket import MasterTicketDetailPage
from app.ui.pages.admin.users_page import AdminUsersPage
from app.ui.pages.admin.tickets_page import AdminTicketsPage
from app.ui.pages.admin.directories_page import AdminDirectoriesPage
from app.ui.pages.admin.reports_page import AdminReportsPage


DETAIL_PAGE_KEY = "__ticket_detail__"
OPERATOR_DETAIL_PAGE_KEY = "__operator_ticket_detail__"
MASTER_DETAIL_PAGE_KEY = "__master_ticket_detail__"
ADMIN_DETAIL_PAGE_KEY = "__admin_ticket_detail__"


PageFactory = Callable[[], QWidget]


@dataclass(frozen=True)
class PageConfig:
    key: str
    title: str
    factory: PageFactory


class MainWindow(QMainWindow):
    def __init__(self, user: UserDTO, db: Database) -> None:
        super().__init__()
        self.user = user
        self.db = db

        self.setWindowTitle(app_config.company_name)
        self.setMinimumSize(1400, 800)

        central_widget = QWidget(self)
        root_layout = QHBoxLayout(central_widget)
        root_layout.setContentsMargins(10, 10, 10, 10)
        root_layout.setSpacing(10)

        self.sidebar = Sidebar(self.user, self)
        self.sidebar.setFixedWidth(220)
        self.sidebar.navigationRequested.connect(self.on_navigation_requested)
        self.sidebar.logoutRequested.connect(self.on_logout_requested)
        root_layout.addWidget(self.sidebar)

        content_container = QWidget(self)
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(10)

        self.stack = QStackedWidget(content_container)
        content_layout.addWidget(self.stack, stretch=1)

        root_layout.addWidget(content_container, stretch=1)

        self.setCentralWidget(central_widget)

        self.pages: dict[str, QWidget] = {}
        self._title_to_key: dict[str, str] = {}
        self._init_pages_for_role()

    def _init_pages_for_role(self) -> None:
        configs = self._build_page_configurations(self.user.role_name)

        titles = [cfg.title for cfg in configs]
        self.sidebar.set_menu_items(titles)
        self._title_to_key = {cfg.title: cfg.key for cfg in configs}

        for cfg in configs:
            page = cfg.factory()
            self.stack.addWidget(page)
            self.pages[cfg.key] = page

        if configs:
            self._set_current_page(configs[0].key)

    def _set_current_page(self, key: str) -> None:
        page = self.pages.get(key)
        if page is not None:
            self.stack.setCurrentWidget(page)

    def on_navigation_requested(self, page: str) -> None:
        """Обрабатывает переходы между страницами по сигналу боковой панели."""

        self._set_current_page(self._title_to_key.get(page, ""))

    def on_ticket_selected(self, ticket_id: int) -> None:
        """Открывает страницу деталей заявки внутри основного окна."""

        existing = self.pages.get(DETAIL_PAGE_KEY)
        if existing is not None:
            self.stack.removeWidget(existing)
            existing.deleteLater()

        detail_page = self._create_detail_page(ticket_id)
        self.stack.addWidget(detail_page)
        self.pages[DETAIL_PAGE_KEY] = detail_page
        self.stack.setCurrentWidget(detail_page)

    def on_admin_ticket_selected(self, ticket_id: int) -> None:
        existing = self.pages.get(ADMIN_DETAIL_PAGE_KEY)
        if existing is not None:
            self.stack.removeWidget(existing)
            existing.deleteLater()

        detail_page = self._create_admin_detail_page(ticket_id)
        self.stack.addWidget(detail_page)
        self.pages[ADMIN_DETAIL_PAGE_KEY] = detail_page
        self.stack.setCurrentWidget(detail_page)

    def on_master_ticket_selected(self, ticket_id: int) -> None:
        existing = self.pages.get(MASTER_DETAIL_PAGE_KEY)
        if existing is not None:
            self.stack.removeWidget(existing)
            existing.deleteLater()

        detail_page = self._create_master_detail_page(ticket_id)
        self.stack.addWidget(detail_page)
        self.pages[MASTER_DETAIL_PAGE_KEY] = detail_page
        self.stack.setCurrentWidget(detail_page)

    def on_operator_ticket_selected(self, ticket_id: int) -> None:
        existing = self.pages.get(OPERATOR_DETAIL_PAGE_KEY)
        if existing is not None:
            self.stack.removeWidget(existing)
            existing.deleteLater()

        detail_page = self._create_operator_detail_page(ticket_id)
        self.stack.addWidget(detail_page)
        self.pages[OPERATOR_DETAIL_PAGE_KEY] = detail_page
        self.stack.setCurrentWidget(detail_page)

    def on_exit(self) -> None:
        try:
            self.db.close()
        finally:
            self.close()

    def on_logout_requested(self) -> None:
        """Выход пользователя: очищает данные авторизации и открывает окно логина."""

        app_config.last_username = None

        # Ленивый импорт, чтобы избежать циклического импорта модулей окон
        from app.ui.windows.login_window import LoginWindow

        try:
            self.db.close()
        finally:
            self.hide()
            login = LoginWindow(self.db)
            login.show()

    def _build_page_configurations(self, role: str) -> list[PageConfig]:
        if role == "Заказчик":
            return [
                PageConfig("tickets", "Мои заявки", self._create_user_tickets_page),
                PageConfig("notifications", "Оповещения", self._create_notifications_page),
            ]

        if role == "Оператор":
            return [
                PageConfig("op_tickets", "Все заявки", self._create_operator_tickets_page),
                PageConfig("notifications", "Оповещения", self._create_notifications_page),
            ]

        if role == "Мастер":
            return [
                PageConfig("master_tickets", "Мои заявки", self._create_master_tickets_page),
                PageConfig("notifications", "Оповещения", self._create_notifications_page),
            ]

        if role == "Менеджер":
            return [
                PageConfig("admin_users", "Пользователи", self._create_admin_users_page),
                PageConfig("admin_tickets", "Все заявки", self._create_admin_tickets_page),
                PageConfig("admin_dirs", "Справочники", self._create_admin_directories_page),
                PageConfig("admin_reports", "Отчёты", self._create_admin_reports_page),
                PageConfig("notifications", "Оповещения", self._create_notifications_page),
            ]

        return [PageConfig("home", "Главная", self._create_placeholder_page)]

    def _create_placeholder_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        label = QLabel(
            "Главная страница. Здесь может быть общая информация и быстрые действия."
        )
        label.setWordWrap(True)
        layout.addWidget(label)
        return page

    def _create_user_tickets_page(self) -> QWidget:
        page = UserTicketsPage(self.user, self.db, self)
        page.ticket_selected.connect(self.on_ticket_selected)
        return page

    def _create_notifications_page(self) -> QWidget:
        return NotificationsPage(self.user, self.db, self)

    def _create_operator_tickets_page(self) -> QWidget:
        page = OperatorTicketsPage(self.user, self.db, self)
        page.ticket_selected.connect(self.on_operator_ticket_selected)
        return page

    def _create_master_tickets_page(self) -> QWidget:
        page = MasterTicketsPage(self.user, self.db, self)
        page.ticket_selected.connect(self.on_master_ticket_selected)
        return page

    def _create_admin_users_page(self) -> QWidget:
        return AdminUsersPage(self.user, self.db, self)

    def _create_admin_tickets_page(self) -> QWidget:
        page = AdminTicketsPage(self.user, self.db, self)
        page.ticket_selected.connect(self.on_admin_ticket_selected)
        return page

    def _create_admin_directories_page(self) -> QWidget:
        return AdminDirectoriesPage(self.user, self.db, self)

    def _create_admin_reports_page(self) -> QWidget:
        return AdminReportsPage(self.user, self.db, self)

    def _create_detail_page(self, ticket_id: int) -> QWidget:
        page = DetailTicketPage(ticket_id, self.user, self.db, self)
        page.ticket_deleted.connect(self._return_to_ticket_list)
        page.ticket_updated.connect(self._refresh_ticket_list)
        return page

    def _create_operator_detail_page(self, ticket_id: int) -> QWidget:
        page = OperatorTicketDetailPage(ticket_id, self.user, self.db, self)
        page.ticket_deleted.connect(self._return_to_operator_ticket_list)
        return page

    def _create_master_detail_page(self, ticket_id: int) -> QWidget:
        return MasterTicketDetailPage(ticket_id, self.user, self.db, self)

    def _create_admin_detail_page(self, ticket_id: int) -> QWidget:
        return OperatorTicketDetailPage(ticket_id, self.user, self.db, self)

    def _return_to_operator_ticket_list(self) -> None:
        if "op_tickets" in self.pages:
            page = self.pages.get("op_tickets")
            if isinstance(page, OperatorTicketsPage):
                page.load_tickets()
            self._set_current_page("op_tickets")

    def _return_to_ticket_list(self) -> None:
        if "tickets" in self.pages:
            page = self.pages.get("tickets")
            if isinstance(page, UserTicketsPage):
                page.load_tickets()
            self._set_current_page("tickets")

    def _refresh_ticket_list(self) -> None:
        page = self.pages.get("tickets")
        if isinstance(page, UserTicketsPage):
            page.load_tickets()

