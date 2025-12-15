from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QFormLayout, QLineEdit, QTextEdit


class TicketBaseForm(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:  # type: ignore[name-defined]
        super().__init__(parent)

        self.form = QFormLayout(self)

        self.type_edit = QLineEdit()
        self.model_edit = QLineEdit()
        self.description_edit = QTextEdit()
        self.description_edit.setMinimumHeight(80)

        self.form.addRow("Тип оргтехники:", self.type_edit)
        self.form.addRow("Модель:", self.model_edit)
        self.form.addRow("Описание проблемы:", self.description_edit)

    def get_values(self) -> tuple[str, str, str]:
        return (
            self.type_edit.text().strip(),
            self.model_edit.text().strip(),
            self.description_edit.toPlainText().strip(),
        )

    def clear(self) -> None:
        self.type_edit.clear()
        self.model_edit.clear()
        self.description_edit.clear()
