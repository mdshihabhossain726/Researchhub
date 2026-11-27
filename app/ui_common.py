"""Shared helpers for the PyQt6 interface: tables, forms, buttons and messages."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QTextEdit, QVBoxLayout,
)

TOPICS_SQL = "SELECT topic_id, topic_name FROM topics ORDER BY topic_name"
STATUSES = ["to_read", "reading", "completed"]
ROLES = ["student", "researcher", "faculty"]
RATINGS = ["1", "2", "3", "4", "5"]

WIDE = {"title", "paper", "citing_paper", "cited_paper", "abstract", "summary", "note_text", "description"}
MEDIUM = {"authors", "topics", "venue", "full_name", "affiliation", "topic_name"}


def error_text(exc):
    """Short, readable text for a database error."""
    diag = getattr(exc, "diag", None)
    message = getattr(diag, "message_primary", None) or str(exc).strip().split("\n")[0]
    detail = getattr(diag, "message_detail", None)
    return message + (f"\n{detail}" if detail else "")


def parse_id(text):
    """'6 - Some title' -> 6"""
    return int(text.split(" - ")[0])


def col_width(column):
    if column in WIDE:
        return 340
    if column in MEDIUM:
        return 200
    return 90 if column.endswith("_id") else 130


def label(text, name=None):
    widget = QLabel(text)
    if name:
        widget.setObjectName(name)
    return widget


def button(text, command, primary=False):
    widget = QPushButton(text)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.setProperty("kind", "primary" if primary else "")
    widget.clicked.connect(lambda _checked=False: command())
    return widget


def button_row(specs):
    """A row of buttons. A spec is (text, command) or (text, command, True) for the main action."""
    row = QHBoxLayout()
    row.setSpacing(8)
    for spec in specs:
        row.addWidget(button(spec[0], spec[1], len(spec) > 2))
    row.addStretch(1)
    return row


def section_into(layout, title, buttons=None):
    """Add a heading, a table and optional buttons to layout. Returns the table."""
    layout.addWidget(label(title, "section"))
    table = DataTable()
    layout.addWidget(table, 1)
    if buttons:
        layout.addLayout(button_row(buttons))
    return table


# ----------------------------------------------------------------------
# Messages
# ----------------------------------------------------------------------
def info(parent, title, text):
    QMessageBox.information(parent, title, text)


def warn(parent, title, text):
    QMessageBox.warning(parent, title, text)


def error(parent, title, text):
    QMessageBox.critical(parent, title, text)


def confirm(parent, title, text):
    answer = QMessageBox.question(parent, title, text,
                                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                  QMessageBox.StandardButton.No)
    return answer == QMessageBox.StandardButton.Yes


# ----------------------------------------------------------------------
# Table
# ----------------------------------------------------------------------
class DataTable(QTableWidget):
    """A table that shows any query result. The first column is always the row's id."""

    def __init__(self):
        super().__init__(0, 0)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.verticalHeader().setVisible(False)
        header = self.horizontalHeader()
        header.setStretchLastSection(True)
        header.setHighlightSections(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.setMinimumHeight(160)

    def load(self, columns, rows):
        self.clearContents()
        self.setRowCount(len(rows))
        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels([c.replace("_", " ").title() for c in columns])
        for index, column in enumerate(columns):
            self.setColumnWidth(index, col_width(column))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                self.setItem(r, c, QTableWidgetItem("" if value is None else str(value).replace("\n", " ")))

    def selected_row(self):
        rows = self.selectionModel().selectedRows()
        if not rows:
            return None
        r = rows[0].row()
        return [self.item(r, c).text() if self.item(r, c) else "" for c in range(self.columnCount())]

    def selected_id(self):
        row = self.selected_row()
        return int(row[0]) if row else None


# ----------------------------------------------------------------------
# Forms
# ----------------------------------------------------------------------
class FormDialog(QDialog):
    """
    A modal form. fields: list of (key, label, kind[, options])
      kind: "entry" | "password" | "text" | "combo" | "multi"
      combo: options is a list of strings
      multi: options is a list of (id, label); the result is a list of ids
    """

    def __init__(self, parent, title, fields, initial=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(480)
        self.fields = fields
        self.widgets = {}
        initial = initial or {}

        form = QFormLayout()
        form.setSpacing(12)
        for field in fields:
            key, text, kind = field[:3]
            options = field[3] if len(field) > 3 else None
            value = initial.get(key)
            if kind in ("entry", "password"):
                widget = QLineEdit("" if value is None else str(value))
                if kind == "password":
                    widget.setEchoMode(QLineEdit.EchoMode.Password)
            elif kind == "text":
                widget = QTextEdit()
                widget.setPlainText(value or "")
                widget.setMinimumHeight(120)
            elif kind == "combo":
                widget = QComboBox()
                widget.addItems(options)
                if value is not None:
                    widget.setCurrentText(str(value))
            elif kind == "multi":
                widget = QListWidget()
                widget.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
                widget.setMinimumHeight(140)
                for option_id, option_label in options:
                    item = QListWidgetItem(option_label)
                    item.setData(Qt.ItemDataRole.UserRole, option_id)
                    widget.addItem(item)
                    if option_id in (value or []):
                        item.setSelected(True)
            else:
                raise ValueError(f"Unknown field kind: {kind}")
            form.addRow(text, widget)
            self.widgets[key] = widget

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save)
        buttons.button(QDialogButtonBox.StandardButton.Save).setProperty("kind", "primary")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 20)
        root.setSpacing(16)
        root.addLayout(form)
        root.addWidget(buttons)
        self.widgets[fields[0][0]].setFocus()

    def values(self):
        out = {}
        for field in self.fields:
            key, kind = field[0], field[2]
            widget = self.widgets[key]
            if kind in ("entry", "password"):
                out[key] = widget.text().strip()
            elif kind == "text":
                out[key] = widget.toPlainText().strip()
            elif kind == "combo":
                out[key] = widget.currentText()
            else:
                out[key] = [widget.item(i).data(Qt.ItemDataRole.UserRole)
                            for i in range(widget.count()) if widget.item(i).isSelected()]
        return out


def ask_form(parent, title, fields, initial=None):
    """Show a modal form. Returns a dict of values, or None if cancelled."""
    dialog = FormDialog(parent, title, fields, initial)
    if dialog.exec() == QDialog.DialogCode.Accepted:
        return dialog.values()
    return None


def show_text(parent, title, text):
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    dialog.resize(640, 480)
    box = QTextEdit()
    box.setReadOnly(True)
    box.setPlainText(text)
    close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    close.rejected.connect(dialog.reject)
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(20, 20, 20, 16)
    layout.addWidget(box)
    layout.addWidget(close)
    dialog.exec()
