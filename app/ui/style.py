"""Theme engine: Light / Dark / System palettes, fonts, generated stylesheet, icons, motion."""
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon

from . import i18n
from .tokens import (DARK, FONT_ARABIC, FONT_FALLBACK, FONT_LATIN, LIGHT, RADIUS,
                     TYPE)


def asset(name) -> Path:
    roots = [Path(getattr(sys, "_MEIPASS", "")), Path(__file__).resolve().parents[2]]
    for r in roots:
        p = r / "assets" / name
        if p.exists():
            return p
    return roots[-1] / "assets" / name


def _windows_reduced_motion():
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        val = ctypes.c_bool(True)
        SPI_GETCLIENTAREAANIMATION = 0x1042
        ctypes.windll.user32.SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(val), 0)
        return not val.value
    except Exception:
        return False


class ThemeManager(QObject):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.mode = "system"        # system | light | dark
        self.user_reduce_motion = False
        self._fonts_loaded = False
        self._app = None

    # ---------------------------------------------------------------- state
    def palette(self):
        return DARK if self.is_dark() else LIGHT

    def is_dark(self):
        if self.mode == "dark":
            return True
        if self.mode == "light":
            return False
        try:
            return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        except Exception:
            return False

    def reduced_motion(self):
        return self.user_reduce_motion or _windows_reduced_motion()

    # ---------------------------------------------------------------- setup
    def install(self, app, mode="system", lang="ar", reduce_motion=False):
        self._app = app
        self.mode = mode
        self.user_reduce_motion = reduce_motion
        i18n.set_language(lang)
        self._load_fonts()
        try:
            QGuiApplication.styleHints().colorSchemeChanged.connect(self._on_system_scheme)
        except Exception:
            pass
        self.apply()

    def _on_system_scheme(self, *_):
        if self.mode == "system":
            self.apply()

    def _load_fonts(self):
        if self._fonts_loaded:
            return
        d = asset("fonts")
        if d.exists():
            for f in sorted(d.glob("*.ttf")):
                QFontDatabase.addApplicationFont(str(f))
        self._fonts_loaded = True

    def families(self):
        if i18n.is_rtl():
            return [FONT_ARABIC, FONT_LATIN, FONT_FALLBACK]
        return [FONT_LATIN, FONT_ARABIC, FONT_FALLBACK]

    def font(self, size=None, weight=None):
        f = QFont()
        f.setFamilies(self.families())
        f.setPointSizeF(size or TYPE["body"])
        if weight:
            f.setWeight(weight)
        f.setHintingPreference(QFont.PreferNoHinting)
        return f

    def set_mode(self, mode):
        self.mode = mode
        self.apply()

    def set_language(self, lang):
        i18n.set_language(lang)
        self.apply()

    def set_reduce_motion(self, on):
        self.user_reduce_motion = bool(on)
        self.changed.emit()

    def apply(self):
        app = self._app or QGuiApplication.instance()
        if app is None:
            return
        app.setLayoutDirection(Qt.RightToLeft if i18n.is_rtl() else Qt.LeftToRight)
        app.setFont(self.font())
        app.setStyleSheet(build_qss(self.palette(), self.families(), i18n.is_rtl()))
        self.changed.emit()

    # ---------------------------------------------------------------- icons
    def icon(self, name, role="text"):
        """role is a palette attribute name (text, muted, primary, danger…) or a hex colour."""
        color = role if role.startswith("#") else getattr(self.palette(), role, role)
        try:
            import qtawesome as qta
            return qta.icon(name, color=color)
        except Exception:
            return QIcon()


theme = ThemeManager()


def icon(name, role="text"):
    return theme.icon(name, role)


def build_qss(p, families, rtl=True):
    start = "right" if rtl else "left"
    fam = ", ".join(f'"{f}"' for f in families)
    r = RADIUS
    check = str(asset("check.png")).replace("\\", "/")
    return f"""
* {{ font-family: {fam}; color: {p.text}; outline: none; }}
QMainWindow, QDialog, #page {{ background: {p.bg}; }}
QToolTip {{ background: {p.sidebar}; color: #F8FAFC; border: none; padding: 6px 8px; border-radius: 6px; }}
QLabel {{ background: transparent; }}

/* ---------- sidebar ---------- */
#sidebar {{ background: {p.sidebar}; }}
#brand {{ color: #FFFFFF; font-size: {TYPE['h3']}pt; font-weight: 700; }}
#brandSub {{ color: {p.sidebar_muted}; font-size: {TYPE['caption']}pt; }}
#navBtn {{ background: transparent; border: none; border-radius: {r['md']}px; padding: 9px 12px;
    color: {p.sidebar_text}; text-align: {start}; font-weight: 500; }}
#navBtn:hover {{ background: {p.sidebar_hover}; }}
#navBtn:checked {{ background: rgba(99, 102, 241, 0.22); color: #FFFFFF; font-weight: 600; }}
#sideFoot {{ color: {p.sidebar_muted}; font-size: {TYPE['caption']}pt; }}

/* ---------- header ---------- */
#header {{ background: {p.bg}; }}
#pageTitle {{ font-size: {TYPE['h1']}pt; font-weight: 700; }}
#pageSub {{ color: {p.muted}; }}
#accountChip {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 16px; padding: 5px 12px; }}

/* ---------- text roles ---------- */
QLabel[role="h1"] {{ font-size: {TYPE['h1']}pt; font-weight: 700; }}
QLabel[role="h2"] {{ font-size: {TYPE['h2']}pt; font-weight: 700; }}
QLabel[role="h3"] {{ font-size: {TYPE['h3']}pt; font-weight: 600; }}
QLabel[role="muted"] {{ color: {p.muted}; }}
QLabel[role="caption"] {{ color: {p.muted}; font-size: {TYPE['caption']}pt; }}
QLabel[role="stat"] {{ font-size: {TYPE['display']}pt; font-weight: 700; }}
QLabel[role="danger"] {{ color: {p.danger}; }}
QLabel[role="success"] {{ color: {p.success}; }}

/* ---------- cards ---------- */
QFrame[card="true"] {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: {r['lg']}px; }}
QFrame[card="hover"] {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: {r['lg']}px; }}
QFrame[card="hover"]:hover {{ border-color: {p.border_strong}; }}
QFrame[card="selected"] {{ background: {p.surface}; border: 1.5px solid {p.primary}; border-radius: {r['lg']}px; }}
QFrame[card="muted"] {{ background: {p.surface_2}; border: 1px dashed {p.border_strong}; border-radius: {r['lg']}px; }}
QFrame[sep="true"] {{ background: {p.border}; max-height: 1px; min-height: 1px; border: none; }}
#actionBar {{ background: {p.surface}; border-top: 1px solid {p.border}; }}

/* ---------- pills ---------- */
QLabel[pill="neutral"] {{ background: {p.surface_2}; color: {p.muted}; border: 1px solid {p.border};
    border-radius: 9px; padding: 1px 8px; font-size: {TYPE['caption']}pt; font-weight: 600; }}
QLabel[pill="primary"] {{ background: {p.primary_soft}; color: {p.primary}; border-radius: 9px; padding: 1px 8px;
    font-size: {TYPE['caption']}pt; font-weight: 600; }}
QLabel[pill="success"] {{ background: {p.success_soft}; color: {p.success}; border-radius: 9px; padding: 1px 8px;
    font-size: {TYPE['caption']}pt; font-weight: 600; }}
QLabel[pill="warning"] {{ background: {p.warning_soft}; color: {p.warning}; border-radius: 9px; padding: 1px 8px;
    font-size: {TYPE['caption']}pt; font-weight: 600; }}
QLabel[pill="danger"] {{ background: {p.danger_soft}; color: {p.danger}; border-radius: 9px; padding: 1px 8px;
    font-size: {TYPE['caption']}pt; font-weight: 600; }}

/* ---------- buttons ---------- */
QPushButton {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.border_strong};
    border-radius: {r['sm']}px; padding: 7px 14px; font-weight: 500; min-height: 18px; }}
QPushButton:hover {{ background: {p.surface_2}; }}
QPushButton:pressed {{ background: {p.track}; }}
QPushButton:focus {{ border-color: {p.primary}; }}
QPushButton:disabled {{ color: {p.subtle}; background: {p.surface_2}; border-color: {p.border}; }}
QPushButton[variant="primary"] {{ background: {p.primary}; color: {p.primary_text}; border: 1px solid {p.primary}; font-weight: 600; }}
QPushButton[variant="primary"]:hover {{ background: {p.primary_hover}; border-color: {p.primary_hover}; }}
QPushButton[variant="primary"]:pressed {{ background: {p.primary_hover}; padding-top: 8px; padding-bottom: 6px; }}
QPushButton[variant="primary"]:disabled {{ background: {p.primary_soft}; color: {p.subtle}; border-color: {p.primary_soft}; }}
QPushButton[variant="danger"] {{ background: {p.danger}; color: #FFFFFF; border: 1px solid {p.danger}; font-weight: 600; }}
QPushButton[variant="danger"]:hover {{ background: {p.danger_hover}; border-color: {p.danger_hover}; }}
QPushButton[variant="danger"]:disabled {{ background: {p.danger_soft}; color: {p.subtle}; border-color: {p.danger_soft}; }}
QPushButton[variant="ghost"] {{ background: transparent; border: 1px solid transparent; color: {p.text}; }}
QPushButton[variant="ghost"]:hover {{ background: {p.surface_2}; border-color: {p.border}; }}
QPushButton[variant="link"] {{ background: transparent; border: none; color: {p.primary}; padding: 4px 6px; font-weight: 600; }}
QPushButton[variant="link"]:hover {{ background: {p.primary_soft}; }}
QPushButton[variant="icon"] {{ background: transparent; border: 1px solid transparent; padding: 5px; border-radius: {r['sm']}px; }}
QPushButton[variant="icon"]:hover {{ background: {p.surface_2}; border-color: {p.border}; }}
QPushButton[variant="seg"] {{ background: transparent; border: none; border-radius: 7px; padding: 5px 12px; color: {p.muted}; }}
QPushButton[variant="seg"]:checked {{ background: {p.surface}; color: {p.text}; font-weight: 600; }}
QPushButton[variant="seg"]:hover:!checked {{ color: {p.text}; }}
QPushButton[variant="tile"] {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: {r['lg']}px;
    padding: 14px; text-align: {start}; }}
QPushButton[variant="tile"]:hover {{ border-color: {p.primary}; background: {p.surface}; }}
QPushButton[variant="tile"]:checked {{ border: 1.5px solid {p.primary}; background: {p.primary_soft}; }}
QPushButton[variant="tile"]:disabled {{ background: {p.surface_2}; color: {p.subtle}; }}
#segGroup {{ background: {p.track}; border-radius: 9px; }}

/* ---------- inputs ---------- */
QLineEdit, QSpinBox, QComboBox, QPlainTextEdit {{ background: {p.surface}; border: 1px solid {p.border_strong};
    border-radius: {r['sm']}px; padding: 7px 10px; selection-background-color: {p.primary}; selection-color: #FFFFFF; }}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus {{ border: 1.5px solid {p.primary}; }}
QLineEdit:disabled {{ color: {p.subtle}; background: {p.surface_2}; }}
QLineEdit[search="true"] {{ padding-left: 30px; padding-right: 30px; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{ background: {p.surface}; border: 1px solid {p.border}; selection-background-color: {p.primary_soft};
    selection-color: {p.text}; padding: 4px; outline: none; }}
QSpinBox::up-button, QSpinBox::down-button {{ width: 16px; border: none; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator, QTableWidget::indicator, QTreeWidget::indicator {{ width: 16px; height: 16px;
    border: 1.5px solid {p.border_strong}; border-radius: 5px; background: {p.surface}; }}
QCheckBox::indicator:checked, QTableWidget::indicator:checked {{ background: {p.primary}; border-color: {p.primary};
    image: url({check}); }}

/* ---------- tables ---------- */
QTableWidget {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: {r['md']}px;
    gridline-color: transparent; alternate-background-color: {p.surface_2};
    selection-background-color: {p.primary_soft}; selection-color: {p.text}; }}
QTableWidget::item {{ padding: 4px 8px; border-bottom: 1px solid {p.border}; }}
QTableWidget::item:focus {{ border: none; }}
QHeaderView::section {{ background: {p.surface_2}; color: {p.muted}; border: none; border-bottom: 1px solid {p.border};
    padding: 9px 8px; font-weight: 600; font-size: {TYPE['small']}pt; }}
QTableCornerButton::section {{ background: {p.surface_2}; border: none; }}

/* ---------- tabs ---------- */
QTabWidget::pane {{ border: none; background: transparent; }}
QTabBar::tab {{ background: transparent; padding: 8px 14px; margin: 0 2px; color: {p.muted}; border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {p.primary}; border-bottom: 2px solid {p.primary}; font-weight: 600; }}
QTabBar::tab:hover:!selected {{ color: {p.text}; }}

/* ---------- misc ---------- */
QProgressBar {{ background: {p.track}; border: none; border-radius: 4px; max-height: 6px; min-height: 6px; text-align: center; }}
QProgressBar::chunk {{ background: {p.primary}; border-radius: 4px; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p.border_strong}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {p.subtle}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {p.border_strong}; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ width: 0; height: 0; background: none; }}
QMenu {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: {r['md']}px; padding: 6px; }}
QMenu::item {{ padding: 7px 16px; border-radius: 6px; }}
QMenu::item:selected {{ background: {p.surface_2}; }}
QMenu::separator {{ height: 1px; background: {p.border}; margin: 4px 6px; }}
QMessageBox {{ background: {p.bg}; }}
"""
