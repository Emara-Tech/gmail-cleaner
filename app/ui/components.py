"""Reusable UI components. Every colour comes from the active theme palette."""
import hashlib

from PySide6.QtCore import (QEasingCurve, QPoint, QPointF, QPropertyAnimation, QRect,
                            QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal, Property)
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QAbstractButton, QDialog, QFrame, QGraphicsDropShadowEffect,
                               QGraphicsOpacityEffect, QHBoxLayout, QLabel, QLayout,
                               QLineEdit, QPushButton, QSizePolicy, QStackedWidget,
                               QStyle, QVBoxLayout, QWidget, QWidgetItem)

from .i18n import tr
from .style import icon, theme
from .tokens import SP


# ---------------------------------------------------------------- helpers
def repolish(w):
    w.style().unpolish(w)
    w.style().polish(w)


def setp(w, **props):
    for k, v in props.items():
        w.setProperty(k, v)
    repolish(w)
    return w


def label(text="", role=None, wrap=False, rich=False):
    lb = QLabel(text)
    if role:
        lb.setProperty("role", role)
    if wrap:
        lb.setWordWrap(True)
    if rich:
        lb.setTextFormat(Qt.RichText)
    return lb


def button(text="", icon_name=None, variant=None, icon_role=None, tooltip=None):
    b = QPushButton(text.replace("&", "&&"))
    if variant:
        b.setProperty("variant", variant)
    if icon_name:
        role = icon_role or {"primary": "primary_text", "danger": "#FFFFFF"}.get(variant, "text")
        b.setIcon(icon(icon_name, role))
        b.setIconSize(QSize(16, 16))
    if tooltip:
        b.setToolTip(tooltip)
        b.setAccessibleName(tooltip)
    b.setCursor(Qt.PointingHandCursor)
    return b


def hline():
    f = QFrame()
    f.setProperty("sep", True)
    return f


def shadow(w, blur=22, y=2):
    if theme.is_dark():
        return w
    eff = QGraphicsDropShadowEffect(w)
    eff.setBlurRadius(blur)
    eff.setOffset(0, y)
    c = QColor(15, 23, 42)
    c.setAlphaF(0.06)
    eff.setColor(c)
    w.setGraphicsEffect(eff)
    return w


def hbox(*items, spacing=SP["xs"], margins=(0, 0, 0, 0)):
    lay = QHBoxLayout()
    lay.setSpacing(spacing)
    lay.setContentsMargins(*margins)
    for it in items:
        if it is None:
            lay.addStretch()
        elif isinstance(it, int):
            lay.addSpacing(it)
        elif isinstance(it, QLayout):
            lay.addLayout(it)
        else:
            lay.addWidget(it)
    return lay


def vbox(*items, spacing=SP["xs"], margins=(0, 0, 0, 0)):
    lay = QVBoxLayout()
    lay.setSpacing(spacing)
    lay.setContentsMargins(*margins)
    for it in items:
        if it is None:
            lay.addStretch()
        elif isinstance(it, int):
            lay.addSpacing(it)
        elif isinstance(it, QLayout):
            lay.addLayout(it)
        else:
            lay.addWidget(it)
    return lay


# ---------------------------------------------------------------- containers
class Card(QFrame):
    def __init__(self, kind="true", padding=SP["md"], spacing=SP["sm"], elevated=False):
        super().__init__()
        self.setProperty("card", kind)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(padding, padding, padding, padding)
        self.lay.setSpacing(spacing)
        if elevated:
            shadow(self)

    def add(self, *ws):
        for w in ws:
            if isinstance(w, QLayout):
                self.lay.addLayout(w)
            else:
                self.lay.addWidget(w)
        return self


class SectionCard(Card):
    """Card with an icon badge, title, optional subtitle and right-side actions."""

    def __init__(self, title, icon_name=None, subtitle=None, actions=()):
        super().__init__()
        head = QHBoxLayout()
        head.setSpacing(SP["sm"])
        if icon_name:
            head.addWidget(IconBadge(icon_name, "primary", 30))
        col = QVBoxLayout()
        col.setSpacing(0)
        self.title = label(title, "h3")
        col.addWidget(self.title)
        if subtitle:
            self.subtitle = label(subtitle, "caption", wrap=True)
            col.addWidget(self.subtitle)
        head.addLayout(col, 1)
        for a in actions:
            head.addWidget(a)
        self.lay.addLayout(head)


# ---------------------------------------------------------------- small visuals
class IconBadge(QWidget):
    """Soft rounded square with an icon — tone is a palette role (primary, success, warning, danger, accent)."""

    def __init__(self, icon_name, tone="primary", size=36, round_=False):
        super().__init__()
        self.icon_name, self.tone, self.round = icon_name, tone, round_
        self.setFixedSize(size, size)

    def paintEvent(self, _):
        p = theme.palette()
        fg = getattr(p, self.tone, p.primary)
        bg = getattr(p, f"{self.tone}_soft", p.primary_soft)
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        qp.setPen(Qt.NoPen)
        qp.setBrush(QColor(bg))
        r = self.rect()
        rad = r.width() / 2 if self.round else r.width() * 0.3
        qp.drawRoundedRect(r, rad, rad)
        s = int(r.width() * 0.5)
        pm = icon(self.icon_name, fg).pixmap(QSize(s, s))
        qp.drawPixmap((r.width() - s) // 2, (r.height() - s) // 2, pm)


class Pill(QLabel):
    def __init__(self, text, kind="neutral"):
        super().__init__(text)
        self.setProperty("pill", kind)
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(22)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def set(self, text, kind=None):
        self.setText(text)
        if kind:
            self.setProperty("pill", kind)
            repolish(self)


class Avatar(QWidget):
    def __init__(self, text, size=32):
        super().__init__()
        self.setFixedSize(size, size)
        self.set_text(text)

    def set_text(self, text):
        self.text = (text or "?").strip()[:1].upper() or "?"
        self.seed = int(hashlib.md5((text or "").encode()).hexdigest(), 16)
        self.update()

    def paintEvent(self, _):
        p = theme.palette()
        tones = [(p.primary_soft, p.primary), (p.accent_soft, p.accent),
                 (p.success_soft, p.success), (p.warning_soft, p.warning)]
        bg, fg = tones[self.seed % len(tones)]
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        qp.setPen(Qt.NoPen)
        qp.setBrush(QColor(bg))
        qp.drawEllipse(self.rect())
        f = theme.font(self.width() * 0.32, QFont.DemiBold)
        qp.setFont(f)
        qp.setPen(QColor(fg))
        qp.drawText(self.rect(), Qt.AlignCenter, self.text)


class Bar(QWidget):
    """Thin horizontal bar; tone is a palette role."""

    def __init__(self, fraction, tone="primary"):
        super().__init__()
        self.fraction, self.tone = max(0.0, min(float(fraction), 1.0)), tone
        self.setMinimumHeight(18)
        self.setMinimumWidth(40)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._anim = 1.0
        if not theme.reduced_motion() and self.fraction > 0:
            self._anim = 0.0
            a = QVariantAnimation(self)
            a.setStartValue(0.0)
            a.setEndValue(1.0)
            a.setDuration(520)
            a.setEasingCurve(QEasingCurve.OutCubic)
            a.valueChanged.connect(self._step)
            QTimer.singleShot(60, a.start)
            self._a = a

    def _step(self, v):
        self._anim = v
        self.update()

    def paintEvent(self, _):
        p = theme.palette()
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        h = 8
        r = QRectF(0, (self.height() - h) / 2, self.width(), h)
        qp.setPen(Qt.NoPen)
        qp.setBrush(QColor(p.track))
        qp.drawRoundedRect(r, h / 2, h / 2)
        w = r.width() * self.fraction * self._anim
        if self.fraction > 0:
            w = max(w, h * self._anim)
        if w > 0:
            fill = QRectF(r.right() - w, r.top(), w, h) if self.isRightToLeft() else QRectF(r.left(), r.top(), w, h)
            qp.setBrush(QColor(getattr(p, self.tone, p.primary)))
            qp.drawRoundedRect(fill, h / 2, h / 2)


# ---------------------------------------------------------------- controls
class Toggle(QAbstractButton):
    """Animated on/off switch."""

    def __init__(self, checked=False, accessible_name=""):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(38, 22)
        self.setAccessibleName(accessible_name)
        self._pos = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"pos", self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._animate)

    def _get(self):
        return self._pos

    def _set(self, v):
        self._pos = v
        self.update()

    pos = Property(float, _get, _set)

    def _animate(self, on):
        end = 1.0 if on else 0.0
        if theme.reduced_motion():
            self._set(end)
            return
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(end)
        self._anim.start()

    def sizeHint(self):
        return QSize(38, 22)

    def paintEvent(self, _):
        p = theme.palette()
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        off, on = QColor(p.border_strong), QColor(p.primary)
        t = self._pos
        track = QColor(int(off.red() + (on.red() - off.red()) * t),
                       int(off.green() + (on.green() - off.green()) * t),
                       int(off.blue() + (on.blue() - off.blue()) * t))
        if not self.isEnabled():
            track.setAlphaF(0.45)
        qp.setPen(Qt.NoPen)
        qp.setBrush(track)
        qp.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 4
        travel = r.width() - d - 4
        x = r.left() + 2 + (travel * (1 - t) if self.isRightToLeft() else travel * t)
        qp.setBrush(QColor("#FFFFFF"))
        qp.drawEllipse(QRectF(x, r.top() + 2, d, d))
        if self.hasFocus():
            qp.setBrush(Qt.NoBrush)
            qp.setPen(QPen(QColor(p.primary), 1.5))
            qp.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 11, 11)


class SearchField(QLineEdit):
    def __init__(self, placeholder=""):
        super().__init__()
        self.setPlaceholderText(placeholder)
        self.setClearButtonEnabled(True)
        self.addAction(icon("mdi6.magnify", "muted"), QLineEdit.LeadingPosition)
        self.setAccessibleName(placeholder)
        self.setMinimumWidth(200)


class Segmented(QFrame):
    changed = Signal(str)

    def __init__(self, options, current=None):
        """options: list of (key, text, icon_name|None)."""
        super().__init__()
        self.setObjectName("segGroup")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)
        self.buttons = {}
        for key, text, ic in options:
            b = button(text, ic, "seg")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self.set(k, emit=True))
            lay.addWidget(b)
            self.buttons[key] = b
        self.set(current or options[0][0])

    def set(self, key, emit=False):
        self.current = key
        for k, b in self.buttons.items():
            b.setChecked(k == key)
        if emit:
            self.changed.emit(key)


# ---------------------------------------------------------------- numbers
class AnimatedNumber(QLabel):
    def __init__(self, role="stat"):
        super().__init__("—")
        self.setProperty("role", role)
        self._value = None
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(700)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(lambda v: self.setText(f"{int(v):,}"))

    def set_value(self, value, prefix=""):
        if value is None:
            self.setText("—")
            self._value = None
            return
        if prefix or theme.reduced_motion() or not isinstance(value, int):
            self.setText(prefix + (f"{value:,}" if isinstance(value, int) else str(value)))
            self._value = value
            return
        start = self._value if isinstance(self._value, int) else 0
        self._value = value
        self._anim.stop()
        self._anim.setStartValue(float(start))
        self._anim.setEndValue(float(value))
        self._anim.start()


class StatCard(Card):
    def __init__(self, title, icon_name, tone="primary"):
        super().__init__(padding=SP["md"], spacing=4)
        top = QHBoxLayout()
        top.setSpacing(SP["sm"])
        self.title = label(title, "muted")
        self.title.setStyleSheet("font-weight:600")
        top.addWidget(self.title, 1)
        top.addWidget(IconBadge(icon_name, tone, 32))
        self.lay.addLayout(top)
        self.value = AnimatedNumber()
        self.sub = label("", "caption")
        self.lay.addWidget(self.value)
        self.lay.addWidget(self.sub)

    def set(self, value, sub="", title=None):
        self.value.set_value(value)
        self.sub.setText(sub)
        if title:
            self.title.setText(title)


# ---------------------------------------------------------------- loading / empty
class Skeleton(QWidget):
    """Shimmering placeholder block; static when reduced motion is on."""

    def __init__(self, height=16, radius=6, width=None):
        super().__init__()
        self.setFixedHeight(height)
        if width:
            self.setFixedWidth(width)
        self.radius = radius
        self._t = 0.0
        self._anim = None
        if not theme.reduced_motion():
            self._anim = QVariantAnimation(self)
            self._anim.setStartValue(0.0)
            self._anim.setEndValue(1.0)
            self._anim.setDuration(1300)
            self._anim.setLoopCount(-1)
            self._anim.valueChanged.connect(self._tick)
            self._anim.start()

    def _tick(self, v):
        self._t = v
        self.update()

    def paintEvent(self, _):
        p = theme.palette()
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        qp.setPen(Qt.NoPen)
        qp.setBrush(QColor(p.skeleton))
        qp.drawRoundedRect(self.rect(), self.radius, self.radius)
        if self._anim:
            from PySide6.QtGui import QLinearGradient
            w = self.width()
            x = -w * 0.4 + (w * 1.4) * self._t
            g = QLinearGradient(x, 0, x + w * 0.4, 0)
            hi = QColor(p.skeleton_hi)
            base = QColor(p.skeleton)
            g.setColorAt(0, base)
            g.setColorAt(0.5, hi)
            g.setColorAt(1, base)
            qp.setBrush(g)
            qp.drawRoundedRect(self.rect(), self.radius, self.radius)


def skeleton_card(lines=4, height=None):
    c = Card()
    c.lay.addWidget(Skeleton(14, width=140))
    for _ in range(lines):
        c.lay.addWidget(Skeleton(10))
    if height:
        c.setMinimumHeight(height)
    return c


class EmptyState(QWidget):
    def __init__(self, icon_name, title, body, action=None):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setSpacing(SP["xs"])
        lay.addStretch()
        lay.addWidget(IconBadge(icon_name, "primary", 64, round_=True), 0, Qt.AlignHCenter)
        lay.addSpacing(SP["xs"])
        t = label(title, "h2")
        t.setAlignment(Qt.AlignCenter)
        b = label(body, "muted", wrap=True)
        b.setAlignment(Qt.AlignCenter)
        b.setMaximumWidth(440)
        lay.addWidget(t)
        lay.addWidget(b, 0, Qt.AlignHCenter)
        if action:
            lay.addSpacing(SP["xs"])
            lay.addWidget(action, 0, Qt.AlignHCenter)
        lay.addStretch()


# ---------------------------------------------------------------- page transitions
class FadeStack(QStackedWidget):
    def set_index(self, i):
        if i == self.currentIndex():
            return
        self.setCurrentIndex(i)
        if theme.reduced_motion():
            return
        w = self.currentWidget()
        eff = QGraphicsOpacityEffect(w)
        w.setGraphicsEffect(eff)
        a = QPropertyAnimation(eff, b"opacity", w)
        a.setDuration(170)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setEasingCurve(QEasingCurve.OutCubic)
        a.finished.connect(lambda: w.setGraphicsEffect(None))
        a.start()
        self._a = a


# ---------------------------------------------------------------- toasts
class Toast(QFrame):
    def __init__(self, host, text, kind="success"):
        super().__init__(host)
        p = theme.palette()
        tone = {"success": p.success, "error": p.danger, "info": p.primary, "warning": p.warning}[kind]
        ic = {"success": "mdi6.check-circle", "error": "mdi6.alert-circle",
              "info": "mdi6.information", "warning": "mdi6.alert"}[kind]
        self.setStyleSheet(
            f"QFrame {{ background:{p.surface}; border:1px solid {p.border}; border-radius:12px; }}"
            f" QLabel {{ border:none; }}")
        shadow(self, 28, 6)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(10)
        i = QLabel()
        i.setPixmap(icon(ic, tone).pixmap(QSize(20, 20)))
        t = QLabel(text)
        t.setWordWrap(len(text) > 70)
        t.setMaximumWidth(460)
        lay.addWidget(i)
        lay.addWidget(t, 1)
        self.setAccessibleName(text)
        self.adjustSize()


class ToastHost:
    """Stacks toasts at the bottom of a window."""

    def __init__(self, window):
        self.window = window
        self.toasts = []

    def show(self, text, kind="success", ms=3600):
        t = Toast(self.window, text, kind)
        t.show()
        t.raise_()
        self.toasts.append(t)
        self._layout()
        if not theme.reduced_motion():
            eff = QGraphicsOpacityEffect(t)
            t.setGraphicsEffect(eff)
            a = QPropertyAnimation(eff, b"opacity", t)
            a.setDuration(180)
            a.setStartValue(0.0)
            a.setEndValue(1.0)
            a.start()
            t._a = a
        QTimer.singleShot(ms, lambda: self._close(t))

    def _close(self, t):
        if t in self.toasts:
            self.toasts.remove(t)
            t.deleteLater()
            self._layout()

    def _layout(self):
        y = self.window.height() - 76
        for t in reversed(self.toasts):
            t.adjustSize()
            x = (self.window.width() - t.width()) // 2
            y -= t.height()
            t.move(max(x, 12), y)
            y -= 8


# ---------------------------------------------------------------- dialogs
class ConfirmDialog(QDialog):
    """Accessible confirmation: clear title, what happens, safe default focus, Esc cancels."""

    def __init__(self, parent, title, body, confirm_text, danger=False, icon_name="mdi6.help-circle-outline",
                 detail=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setAccessibleName(title)
        self.setModal(True)
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 18)
        lay.setSpacing(SP["sm"])
        head = QHBoxLayout()
        head.setSpacing(SP["sm"])
        head.addWidget(IconBadge(icon_name, "danger" if danger else "primary", 40, round_=True), 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(4)
        col.addWidget(label(title, "h3"))
        b = label(body, "muted", wrap=True)
        b.setMaximumWidth(440)
        col.addWidget(b)
        if detail:
            col.addWidget(label(detail, "caption", wrap=True))
        head.addLayout(col, 1)
        lay.addLayout(head)
        lay.addSpacing(SP["xs"])
        row = QHBoxLayout()
        row.addStretch()
        self.cancel = button(tr("cancel"))
        self.ok = button(confirm_text, None, "danger" if danger else "primary")
        self.cancel.clicked.connect(self.reject)
        self.ok.clicked.connect(self.accept)
        row.addWidget(self.cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)
        (self.cancel if danger else self.ok).setDefault(True)
        (self.cancel if danger else self.ok).setFocus()

    @staticmethod
    def ask(parent, title, body, confirm_text, danger=False, icon_name="mdi6.help-circle-outline", detail=None):
        return ConfirmDialog(parent, title, body, confirm_text, danger, icon_name, detail).exec() == QDialog.Accepted


def notice(parent, title, body, kind="info"):
    d = ConfirmDialog(parent, title, body, tr("ok"), False,
                      {"info": "mdi6.information-outline", "error": "mdi6.alert-circle-outline"}[kind])
    d.cancel.hide()
    d.exec()


# ---------------------------------------------------------------- chips
class FlowLayout(QLayout):
    def __init__(self, spacing=6):
        super().__init__()
        self._items = []
        self._sp = spacing

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return self._do(QRect(0, 0, w, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        s = QSize()
        for it in self._items:
            s = s.expandedTo(it.minimumSize())
        return s + QSize(2, 2)

    def _do(self, rect, test):
        rtl = self.parentWidget() and self.parentWidget().isRightToLeft()
        x, y, line_h = rect.x(), rect.y(), 0
        for it in self._items:
            sz = it.sizeHint()
            if x + sz.width() > rect.right() and line_h > 0:
                x = rect.x()
                y += line_h + self._sp
                line_h = 0
            if not test:
                gx = rect.right() - (x - rect.x()) - sz.width() + 1 if rtl else x
                it.setGeometry(QRect(QPoint(gx, y), sz))
            x += sz.width() + self._sp
            line_h = max(line_h, sz.height())
        return y + line_h - rect.y()


class Chip(QFrame):
    removed = Signal(str)

    def __init__(self, text):
        super().__init__()
        p = theme.palette()
        self.text = text
        self.setStyleSheet(f"QFrame {{ background:{p.surface_2}; border:1px solid {p.border}; border-radius:13px; }}"
                           " QLabel { border:none; }")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 3, 4, 3)
        lay.setSpacing(4)
        lb = QLabel(text)
        lb.setTextInteractionFlags(Qt.TextSelectableByMouse)
        x = QPushButton()
        x.setProperty("variant", "icon")
        x.setIcon(icon("mdi6.close", "muted"))
        x.setIconSize(QSize(12, 12))
        x.setFixedSize(20, 20)
        x.setToolTip(tr("delete"))
        x.setAccessibleName(f"{tr('delete')} {text}")
        x.setCursor(Qt.PointingHandCursor)
        x.clicked.connect(lambda: self.removed.emit(self.text))
        lay.addWidget(lb)
        lay.addWidget(x)


class ChipInput(QWidget):
    changed = Signal()

    def __init__(self, values, placeholder, ltr=False):
        super().__init__()
        self.values = list(values)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(SP["xs"])
        row = QHBoxLayout()
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(placeholder)
        self.edit.setAccessibleName(placeholder)
        if ltr:
            self.edit.setLayoutDirection(Qt.LeftToRight)
        self.edit.returnPressed.connect(self.add_from_edit)
        add = button(tr("protect.add"), "mdi6.plus")
        add.clicked.connect(self.add_from_edit)
        row.addWidget(self.edit, 1)
        row.addWidget(add)
        v.addLayout(row)
        self.area = QWidget()
        self.flow = FlowLayout()
        self.area.setLayout(self.flow)
        v.addWidget(self.area)
        self._render()

    def add_from_edit(self):
        for part in self.edit.text().replace("،", ",").split(","):
            t = part.strip()
            if t and t not in self.values:
                self.values.append(t)
        self.edit.clear()
        self._render()
        self.changed.emit()

    def remove(self, text):
        if text in self.values:
            self.values.remove(text)
            self._render()
            self.changed.emit()

    def set_values(self, values):
        self.values = list(values)
        self._render()

    def _render(self):
        while self.flow.count():
            it = self.flow.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for t in self.values:
            c = Chip(t)
            c.removed.connect(self.remove)
            self.flow.addWidget(c)
        self.area.updateGeometry()


# ---------------------------------------------------------------- success animation
class SuccessBurst(QWidget):
    """Circle + check that draws itself, then fades — shown after a cleanup."""

    def __init__(self, host):
        super().__init__(host)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.resize(120, 120)
        self.t = 0.0

    def play(self):
        host = self.parentWidget()
        self.move((host.width() - self.width()) // 2, (host.height() - self.height()) // 2)
        self.show()
        self.raise_()
        a = QVariantAnimation(self)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setDuration(1100)
        a.valueChanged.connect(self._tick)
        a.finished.connect(self.deleteLater)
        a.start()
        self._a = a

    def _tick(self, v):
        self.t = v
        self.update()

    def paintEvent(self, _):
        p = theme.palette()
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        fade = 1.0 if self.t < 0.7 else max(0.0, 1 - (self.t - 0.7) / 0.3)
        grow = min(self.t / 0.35, 1.0)
        c = QColor(p.success)
        c.setAlphaF(0.95 * fade)
        qp.setPen(Qt.NoPen)
        qp.setBrush(c)
        d = 84 * (0.6 + 0.4 * QEasingCurve(QEasingCurve.OutBack).valueForProgress(grow))
        qp.drawEllipse(QPointF(60, 60), d / 2, d / 2)
        prog = max(0.0, min((self.t - 0.25) / 0.35, 1.0))
        if prog > 0:
            pen = QPen(QColor(255, 255, 255, int(255 * fade)), 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            qp.setPen(pen)
            path = QPainterPath(QPointF(42, 61))
            pts = [QPointF(55, 74), QPointF(79, 48)]
            seg1 = min(prog / 0.4, 1.0)
            path.lineTo(QPointF(42 + (55 - 42) * seg1, 61 + (74 - 61) * seg1))
            if prog > 0.4:
                s2 = (prog - 0.4) / 0.6
                path.lineTo(QPointF(55 + (79 - 55) * s2, 74 + (48 - 74) * s2))
            qp.drawPath(path)


def play_success(host):
    if theme.reduced_motion():
        return
    SuccessBurst(host).play()
