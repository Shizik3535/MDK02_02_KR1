from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHeaderView
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QHBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
)

from app.database.database import Database
from app.DTO.user import UserDTO


class AdminReportsPage(QWidget):
    def __init__(self, user: UserDTO, db: Database, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.user = user
        self.db = db

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.addWidget(QLabel("<h2>Отчёты / МТР</h2>"))
        header.addStretch(1)
        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.clicked.connect(self.load)
        header.addWidget(self.refresh_btn)
        layout.addLayout(header)

        layout.addWidget(QLabel("<b>Свод по запросам запчастей (МТР)</b>"))
        self.mtr_table = QTableWidget(self)
        self.mtr_table.setColumnCount(2)
        self.mtr_table.setHorizontalHeaderLabels(["Запчасть", "Кол-во"])
        self.mtr_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.mtr_table.verticalHeader().setVisible(False)
        self.mtr_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.mtr_table, stretch=1)

        layout.addWidget(QLabel("<b>Свод по отчётам мастеров</b>"))
        self.reports_table = QTableWidget(self)
        self.reports_table.setColumnCount(3)
        self.reports_table.setHorizontalHeaderLabels(["Пользователь", "Кол-во отчётов", "Минут"])
        self.reports_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.reports_table.verticalHeader().setVisible(False)
        self.reports_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.reports_table, stretch=1)

        self.load()

    def load(self) -> None:
        mtr = self.db.get_mtr_summary()
        self.mtr_table.setRowCount(len(mtr))
        for r, row in enumerate(mtr):
            self.mtr_table.setItem(r, 0, QTableWidgetItem(str(row.get("part_name") or "")))
            self.mtr_table.setItem(r, 1, QTableWidgetItem(str(row.get("total_qty") or 0)))
        self.mtr_table.resizeColumnsToContents()
        self.mtr_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)


        rep = self.db.get_work_reports_summary()
        self.reports_table.setRowCount(len(rep))
        for r, row in enumerate(rep):
            self.reports_table.setItem(r, 0, QTableWidgetItem(str(row.get("created_by") or "")))
            self.reports_table.setItem(r, 1, QTableWidgetItem(str(row.get("reports_count") or 0)))
            self.reports_table.setItem(r, 2, QTableWidgetItem(str(row.get("total_minutes") or 0)))
        self.reports_table.resizeColumnsToContents()
        self.reports_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

