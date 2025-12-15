from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QPushButton, QLineEdit, QScrollArea


class TicketListPageBase(QWidget):
    ticket_selected = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[Any] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        header_row = QHBoxLayout()
        header_row.setSpacing(8)

        self._header_label = QLabel(self.get_title_html())
        self._header_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        header_row.addWidget(self._header_label)
        header_row.addStretch(1)

        self._build_header_actions(header_row)
        layout.addLayout(header_row)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(6)

        self.search_edit = QLineEdit(self)
        self.search_edit.setPlaceholderText(self.get_search_placeholder())
        self.search_edit.textChanged.connect(self.load_items)
        filter_row.addWidget(self.search_edit, stretch=2)

        self.filters_button = QPushButton("Фильтры", self)
        self.filters_button.clicked.connect(self.open_filters)
        filter_row.addWidget(self.filters_button)

        layout.addLayout(filter_row)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        layout.addWidget(self.scroll, stretch=1)

        self.container = QWidget(self.scroll)
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(10)
        self.scroll.setWidget(self.container)

    def get_title_html(self) -> str:
        raise NotImplementedError

    def get_search_placeholder(self) -> str:
        return "Поиск"

    def _build_header_actions(self, header_row: QHBoxLayout) -> None:
        # override in subclasses
        return

    def open_filters(self) -> None:
        raise NotImplementedError

    def fetch_items(self, *, search: str | None) -> list[Any]:
        raise NotImplementedError

    def create_card_widget(self, item: Any) -> QWidget:
        raise NotImplementedError

    def load_items(self) -> None:
        search = self.search_edit.text().strip() or None
        self._items = self.fetch_items(search=search)
        self._render_items()

    def _render_items(self) -> None:
        while self.container_layout.count():
            item = self.container_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)

        if not self._items:
            placeholder = QLabel("Заявок не найдено")
            placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.container_layout.addWidget(placeholder)
            self.container_layout.addStretch(1)
            return

        for it in self._items:
            card = self.create_card_widget(it)
            self.container_layout.addWidget(card)

        self.container_layout.addStretch(1)
