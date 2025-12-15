from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QHBoxLayout,
    QPushButton,
    QListWidget,
    QTabWidget,
    QMessageBox,
    QInputDialog,
)

from app.database.database import Database
from app.DTO.user import UserDTO


class AdminDirectoriesPage(QWidget):
    def __init__(self, user: UserDTO, db: Database, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        layout.addWidget(QLabel("<h2>Справочники</h2>"))

        self.tabs = QTabWidget(self)
        layout.addWidget(self.tabs, stretch=1)

        self._init_statuses_tab()
        self._init_priorities_tab()
        self._init_types_tab()
        self._init_parts_tab()

        self._reload_all()

    def _init_list_tab(self, title: str):
        tab = QWidget(self)
        root = QVBoxLayout(tab)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        header = QHBoxLayout()
        header.addWidget(QLabel(f"<b>{title}</b>"))
        header.addStretch(1)
        add_btn = QPushButton("Добавить")
        del_btn = QPushButton("Удалить")
        header.addWidget(add_btn)
        header.addWidget(del_btn)
        root.addLayout(header)

        list_widget = QListWidget(tab)
        root.addWidget(list_widget, stretch=1)
        return tab, list_widget, add_btn, del_btn

    def _init_statuses_tab(self) -> None:
        tab, lw, add_btn, del_btn = self._init_list_tab("Статусы")
        self.status_list = lw
        add_btn.clicked.connect(self._add_status)
        del_btn.clicked.connect(self._delete_status)
        self.tabs.addTab(tab, "Статусы")

    def _init_priorities_tab(self) -> None:
        tab, lw, add_btn, del_btn = self._init_list_tab("Приоритеты")
        self.priority_list = lw
        add_btn.clicked.connect(self._add_priority)
        del_btn.clicked.connect(self._delete_priority)
        self.tabs.addTab(tab, "Приоритеты")

    def _init_types_tab(self) -> None:
        tab, lw, add_btn, del_btn = self._init_list_tab("Типы заявок")
        self.types_list = lw
        add_btn.clicked.connect(self._add_type)
        del_btn.clicked.connect(self._delete_type)
        self.tabs.addTab(tab, "Типы")

    def _init_parts_tab(self) -> None:
        tab = QWidget(self)
        root = QVBoxLayout(tab)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        header = QHBoxLayout()
        header.addWidget(QLabel("<b>Запчасти</b>"))
        header.addStretch(1)
        self.add_part_btn = QPushButton("Добавить")
        self.del_part_btn = QPushButton("Удалить")
        self.refresh_parts_btn = QPushButton("Обновить")
        header.addWidget(self.add_part_btn)
        header.addWidget(self.del_part_btn)
        header.addWidget(self.refresh_parts_btn)
        root.addLayout(header)

        self.parts_list = QListWidget(tab)
        root.addWidget(self.parts_list, stretch=1)

        self.add_part_btn.clicked.connect(self._add_part)
        self.del_part_btn.clicked.connect(self._delete_part)
        self.refresh_parts_btn.clicked.connect(self._reload_parts)

        self.tabs.addTab(tab, "Запчасти")

    def _reload_all(self) -> None:
        self._reload_statuses()
        self._reload_priorities()
        self._reload_types()
        self._reload_parts()

    def _reload_statuses(self) -> None:
        self.status_list.clear()
        for s in self.db.get_all_ticket_statuses():
            self.status_list.addItem(s)

    def _reload_priorities(self) -> None:
        self.priority_list.clear()
        for p in self.db.get_all_ticket_priorities():
            self.priority_list.addItem(p)

    def _reload_types(self) -> None:
        self.types_list.clear()
        for t in self.db.get_all_ticket_types():
            self.types_list.addItem(t)

    def _reload_parts(self) -> None:
        self.parts_list.clear()
        parts = self.db.get_all_repair_parts()
        for p in parts:
            self.parts_list.addItem(f"#{p['id']} {p['name']} ({p['price']})")

    def _add_status(self) -> None:
        name, ok = QInputDialog.getText(self, "Статус", "Название статуса:")
        if not ok:
            return
        name = name.strip()
        if not name:
            return
        try:
            self.db.add_ticket_status(name)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        self._reload_statuses()

    def _delete_status(self) -> None:
        item = self.status_list.currentItem()
        if not item:
            QMessageBox.warning(self, "Ошибка", "Выберите статус")
            return
        try:
            self.db.delete_ticket_status(item.text())
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        self._reload_statuses()

    def _add_priority(self) -> None:
        name, ok = QInputDialog.getText(self, "Приоритет", "Название приоритета:")
        if not ok:
            return
        name = name.strip()
        if not name:
            return
        try:
            self.db.add_ticket_priority(name)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        self._reload_priorities()

    def _delete_priority(self) -> None:
        item = self.priority_list.currentItem()
        if not item:
            QMessageBox.warning(self, "Ошибка", "Выберите приоритет")
            return
        try:
            self.db.delete_ticket_priority(item.text())
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        self._reload_priorities()

    def _add_type(self) -> None:
        name, ok = QInputDialog.getText(self, "Тип заявки", "Название типа заявки:")
        if not ok:
            return
        name = name.strip()
        if not name:
            return
        try:
            self.db.add_ticket_type(name)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        self._reload_types()

    def _delete_type(self) -> None:
        item = self.types_list.currentItem()
        if not item:
            QMessageBox.warning(self, "Ошибка", "Выберите тип")
            return
        try:
            self.db.delete_ticket_type(item.text())
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        self._reload_types()

    def _add_part(self) -> None:
        name, ok = QInputDialog.getText(self, "Запчасть", "Название запчасти:")
        if not ok:
            return
        name = name.strip()
        if not name:
            return

        price, ok = QInputDialog.getDouble(self, "Запчасть", "Цена:", decimals=2, min=0)
        if not ok:
            return

        try:
            self.db.add_repair_part(name=name, price=float(price))
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        self._reload_parts()

    def _delete_part(self) -> None:
        item = self.parts_list.currentItem()
        if not item:
            QMessageBox.warning(self, "Ошибка", "Выберите запчасть")
            return
        text = item.text()
        if not text.startswith("#"):
            return
        try:
            part_id = int(text.split()[0][1:])
            self.db.delete_repair_part(part_id)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        self._reload_parts()
