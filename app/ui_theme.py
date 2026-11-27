"""Colours and the Qt style sheet (QSS) that gives the app its look."""

PRIMARY = "#4F46E5"
PRIMARY_DARK = "#4338CA"
TEXT = "#0F172A"
MUTED = "#64748B"
BORDER = "#DDE3EE"
PAGE = "#F4F6FB"
SOFT = "#E8EBFD"
SUCCESS = "#16A34A"
DANGER = "#DC2626"

STYLESHEET = f"""
* {{ font-family: "Segoe UI"; font-size: 10pt; color: {TEXT}; }}

QWidget#authPage, QWidget#mainPage {{ background: {PAGE}; }}

QFrame#card {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; }}

QLabel#appTitle {{ color: {PRIMARY}; font-size: 20pt; font-weight: bold; }}
QLabel#cardTitle {{ color: {PRIMARY}; font-size: 24pt; font-weight: bold; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#section {{ font-size: 12pt; font-weight: bold; margin-top: 4px; }}
QLabel#fieldLabel {{ font-weight: bold; margin-top: 10px; }}
QLabel#summary {{ color: {PRIMARY}; font-weight: bold; }}
QLabel#avatar {{ background: {PRIMARY}; color: #FFFFFF; border-radius: 22px;
                 font-weight: bold; font-size: 12pt; }}

QPushButton {{ background: #FFFFFF; border: 1px solid {BORDER}; border-radius: 8px; padding: 8px 16px; }}
QPushButton:hover {{ background: {SOFT}; border-color: #C7D2FE; }}
QPushButton:pressed {{ background: #E0E7FF; }}
QPushButton:disabled {{ color: #94A3B8; background: #F1F5F9; }}
QPushButton[kind="primary"] {{ background: {PRIMARY}; color: #FFFFFF; border: 1px solid {PRIMARY}; font-weight: bold; }}
QPushButton[kind="primary"]:hover {{ background: {PRIMARY_DARK}; border-color: {PRIMARY_DARK}; }}
QPushButton[kind="primary"]:disabled {{ background: #A5B4FC; border-color: #A5B4FC; color: #FFFFFF; }}
QPushButton[kind="toggle"] {{ background: #F1F5F9; border: 1px solid transparent; color: {MUTED};
                              font-weight: bold; padding: 10px; }}
QPushButton[kind="toggle"]:checked {{ background: {PRIMARY}; color: #FFFFFF; }}

QLineEdit, QComboBox, QTextEdit, QListWidget {{
    background: #FFFFFF; border: 1px solid {BORDER}; border-radius: 8px; padding: 7px 10px;
    selection-background-color: {PRIMARY}; selection-color: #FFFFFF;
}}
QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{ border: 1px solid {PRIMARY}; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox QAbstractItemView {{ background: #FFFFFF; border: 1px solid {BORDER};
                               selection-background-color: {SOFT}; selection-color: {TEXT}; }}

QTableWidget {{
    background: #FFFFFF; alternate-background-color: #F8FAFC; border: 1px solid {BORDER};
    border-radius: 10px; selection-background-color: {PRIMARY}; selection-color: #FFFFFF; gridline-color: #EEF2F7;
}}
QTableWidget::item {{ padding: 4px 8px; }}
QHeaderView::section {{ background: {SOFT}; color: {TEXT}; border: none; border-bottom: 1px solid {BORDER};
                        padding: 8px; font-weight: bold; }}

QTabWidget::pane {{ border: none; background: #FFFFFF; border-radius: 12px; }}
QTabBar::tab {{ background: transparent; color: {MUTED}; padding: 10px 20px; font-weight: bold; border: none; }}
QTabBar::tab:selected {{ color: {PRIMARY}; border-bottom: 3px solid {PRIMARY}; }}
QTabBar::tab:hover:!selected {{ color: {TEXT}; }}

QDialog, QMessageBox {{ background: {PAGE}; }}
QMessageBox QLabel {{ min-width: 260px; }}
"""


def apply_light_palette(app):
    """Keep dialogs and native widgets light even when Windows uses dark mode."""
    from PyQt6.QtGui import QColor, QPalette
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(PAGE))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Base, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#F8FAFC"))
    palette.setColor(QPalette.ColorRole.Text, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Button, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(PRIMARY))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    app.setPalette(palette)
