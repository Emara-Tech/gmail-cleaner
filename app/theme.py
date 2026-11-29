"""Visual theme: colors, stylesheet and icons."""
import sys
from pathlib import Path

# One accent (blue) + slate neutrals. Other colours only where they mean something.
ACCENT = "#2563EB"
ACCENT_DARK = "#1D4ED8"
ACCENT_SOFT = "#EFF4FF"
DANGER = "#DC2626"      # unread, destructive actions
DANGER_SOFT = "#FEF2F2"
WARN = "#D97706"        # clutter (promotions/social)
WARN_SOFT = "#FFF7ED"
SUCCESS = "#16A34A"
SIDEBAR = "#0F172A"
BG = "#F4F6FA"
CARD = "#FFFFFF"
BORDER = "#E5E9F0"
TRACK = "#EDF1F7"
TEXT = "#0F172A"
MUTED = "#64748B"

QSS = f"""
* {{ font-family: "Segoe UI", "Noto Sans Arabic", sans-serif; font-size: 10pt; color: {TEXT}; }}
QMainWindow, #page {{ background: {BG}; }}
QDialog {{ background: {BG}; }}

/* sidebar */
#sidebar {{ background: {SIDEBAR}; }}
#sidebar QLabel#brand {{ color: white; font-size: 13pt; font-weight: 700; }}
#sidebar QLabel#brandSub {{ color: #94A3B8; font-size: 8.5pt; }}
#nav {{ background: transparent; border: none; outline: none; }}
#nav::item {{ color: #CBD5E1; padding: 10px 14px; margin: 2px 8px; border-radius: 8px; }}
#nav::item:hover {{ background: #1E293B; color: white; }}
#nav::item:selected {{ background: {ACCENT}; color: white; }}
#sidebar QLabel#ver {{ color: #64748B; font-size: 8pt; }}

/* header */
#header {{ background: {CARD}; border-bottom: 1px solid {BORDER}; }}
#header QLabel#pageTitle {{ font-size: 15pt; font-weight: 700; }}
#chip {{ background: {ACCENT_SOFT}; border: 1px solid #C7D7FE; border-radius: 14px; padding: 4px 12px;
         color: {ACCENT_DARK}; font-weight: 600; }}
#chipOff {{ background: #F8FAFC; border: 1px solid {BORDER}; border-radius: 14px; padding: 4px 12px;
            color: {MUTED}; }}

/* cards */
#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 14px; }}
QLabel#cardTitle {{ font-size: 11.5pt; font-weight: 700; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#hint {{ color: {MUTED}; font-size: 9pt; }}

/* buttons */
QPushButton {{ background: {CARD}; border: 1px solid #CBD5E1; border-radius: 8px; padding: 7px 14px; }}
QPushButton:hover {{ background: #F8FAFC; border-color: #94A3B8; }}
QPushButton:pressed {{ background: #E2E8F0; }}
QPushButton:disabled {{ color: #94A3B8; background: #F1F5F9; border-color: {BORDER}; }}
QPushButton[kind="primary"] {{ background: {ACCENT}; color: white; border: none; font-weight: 600; }}
QPushButton[kind="primary"]:hover {{ background: {ACCENT_DARK}; }}
QPushButton[kind="primary"]:disabled {{ background: #93C5FD; color: white; }}
QPushButton[kind="danger"] {{ background: {DANGER}; color: white; border: none; font-weight: 600; }}
QPushButton[kind="danger"]:hover {{ background: #B91C1C; }}
QPushButton[kind="danger"]:disabled {{ background: #FCA5A5; color: white; }}
QPushButton[kind="ghost"] {{ background: transparent; border: none; color: {ACCENT}; }}
QPushButton[kind="ghost"]:hover {{ background: {ACCENT_SOFT}; }}
QPushButton[kind="small"] {{ padding: 3px 10px; font-size: 9pt; }}

/* inputs */
QLineEdit, QSpinBox, QComboBox, QPlainTextEdit {{ background: white; border: 1px solid #CBD5E1;
    border-radius: 8px; padding: 6px 8px; selection-background-color: {ACCENT}; }}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus {{ border: 1px solid {ACCENT}; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator, QTableWidget::indicator {{ width: 16px; height: 16px; border: 1.5px solid #94A3B8;
    border-radius: 4px; background: white; }}
QCheckBox::indicator:checked, QTableWidget::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT};
    image: url(@CHECK@); }}

/* tables */
QTableWidget {{ background: white; border: 1px solid {BORDER}; border-radius: 10px;
    gridline-color: transparent; alternate-background-color: #F8FAFC;
    selection-background-color: {ACCENT_SOFT}; selection-color: {TEXT}; }}
QTableWidget::item {{ padding: 4px 6px; border-bottom: 1px solid #F1F5F9; }}
QTableWidget::item:focus {{ border: none; outline: none; }}
QHeaderView::section {{ background: #F8FAFC; border: none; border-bottom: 1px solid {BORDER};
    padding: 8px 6px; font-weight: 600; color: #334155; }}
QTableCornerButton::section {{ background: #F8FAFC; border: none; }}

/* tabs inside dialogs */
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 10px; background: white; top: -1px; }}
QTabBar::tab {{ background: transparent; padding: 8px 16px; margin: 0 2px; color: {MUTED};
    border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {ACCENT}; border-bottom: 2px solid {ACCENT}; font-weight: 600; }}

/* progress / status */
#statusbar {{ background: {CARD}; border-top: 1px solid {BORDER}; }}
QProgressBar {{ background: #E2E8F0; border: none; border-radius: 6px; height: 10px; text-align: center;
    font-size: 8pt; color: {TEXT}; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 6px; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: #CBD5E1; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {SIDEBAR}; color: white; border: none; padding: 6px; border-radius: 6px; }}
QMessageBox QLabel {{ font-size: 10pt; }}
"""


def stylesheet():
    """QSS with asset paths resolved for this machine."""
    return QSS.replace("@CHECK@", str(asset("check.png")).replace("\\", "/"))


def icon(name, color=TEXT):
    """Material Design icon via qtawesome; empty icon if unavailable."""
    try:
        import qtawesome as qta
        return qta.icon(name, color=color)
    except Exception:
        from PySide6.QtGui import QIcon
        return QIcon()


def asset(name) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    for p in (base / "assets" / name, Path(__file__).resolve().parent.parent / "assets" / name):
        if p.exists():
            return p
    return base / "assets" / name


def kind(button, k):
    button.setProperty("kind", k)
    button.style().unpolish(button)
    button.style().polish(button)
    return button
