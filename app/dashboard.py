"""Email dashboard: totals, categories, age and top senders — one accent colour,
semantic colours only where they carry meaning (unread = red, clutter = amber)."""
from datetime import datetime

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QPushButton, QScrollArea, QStackedWidget,
                               QVBoxLayout, QWidget)

from theme import (ACCENT, ACCENT_SOFT, BORDER, DANGER, DANGER_SOFT, MUTED, TEXT,
                   TRACK, WARN, WARN_SOFT, icon, kind)


def num(n):
    return f"{n:,}"


def badge(icon_name, color, soft, size=40):
    """Round soft-coloured circle with an icon inside."""
    lbl = QLabel()
    lbl.setFixedSize(size, size)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setStyleSheet(f"background:{soft}; border-radius:{size // 2}px;")
    lbl.setPixmap(icon(icon_name, color).pixmap(QSize(size // 2, size // 2)))
    return lbl


class Tile(QFrame):
    def __init__(self, title, icon_name, color=ACCENT, soft=ACCENT_SOFT):
        super().__init__()
        self.setObjectName("card")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(14)
        lay.addWidget(badge(icon_name, color, soft, 46), 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(2)
        self.title = QLabel(title)
        self.title.setStyleSheet(f"color:{MUTED}; font-weight:600;")
        self.value = QLabel("—")
        self.value.setStyleSheet(f"font-size:20pt; font-weight:700; color:{TEXT};")
        self.sub = QLabel("")
        self.sub.setStyleSheet(f"color:{MUTED}; font-size:9pt;")
        col.addWidget(self.title)
        col.addWidget(self.value)
        col.addWidget(self.sub)
        lay.addLayout(col, 1)

    def set(self, value, sub="", title=None):
        self.value.setText(num(value) if isinstance(value, int) else str(value))
        self.sub.setText(sub)
        if title:
            self.title.setText(title)


class Bar(QWidget):
    """A horizontal bar drawn with QPainter (no chart library needed)."""

    def __init__(self, fraction, color):
        super().__init__()
        self.fraction, self.color = max(0.0, min(fraction, 1.0)), QColor(color)
        self.setMinimumHeight(22)
        self.setMinimumWidth(50)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        h = 10
        r = self.rect()
        r.setTop(r.center().y() - h // 2)
        r.setHeight(h)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(TRACK))
        p.drawRoundedRect(r, h / 2, h / 2)
        w = max(int(r.width() * self.fraction), h if self.fraction > 0 else 0)
        if w > 0:
            fill = r.adjusted(r.width() - w, 0, 0, 0) if self.isRightToLeft() \
                else r.adjusted(0, 0, w - r.width(), 0)
            p.setBrush(self.color)
            p.drawRoundedRect(fill, h / 2, h / 2)


class Section(QFrame):
    clean_requested = Signal(str, str)  # name, query

    def __init__(self, title, icon_name):
        super().__init__()
        self.setObjectName("card")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(20, 16, 20, 16)
        self.lay.setSpacing(12)
        head = QHBoxLayout()
        head.setSpacing(10)
        head.addWidget(badge(icon_name, ACCENT, ACCENT_SOFT, 32))
        self.head = QLabel(title)
        self.head.setObjectName("cardTitle")
        head.addWidget(self.head)
        head.addStretch()
        self.lay.addLayout(head)
        self.grid = QGridLayout()
        self.grid.setColumnStretch(1, 1)
        self.grid.setHorizontalSpacing(14)
        self.grid.setVerticalSpacing(8)
        self.lay.addLayout(self.grid)
        self.lay.addStretch()

    def set_rows(self, rows, total=None, title=None, highlight=()):
        """rows: list of (label, count, unread, query|None[, approx]).
        Rows whose query is in `highlight` are drawn in amber (clutter)."""
        if title:
            self.head.setText(title)
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.deleteLater()
        top = max([r[1] for r in rows] + [1])
        base = total or sum(r[1] for r in rows) or 1
        for i, row in enumerate(rows):
            label, count, unread, query = row[:4]
            approx = row[4] if len(row) > 4 else False
            color = WARN if query in highlight else ACCENT
            name = QLabel(label)
            name.setMinimumWidth(110)
            self.grid.addWidget(name, i, 0)
            self.grid.addWidget(Bar(count / top, color), i, 1)
            pct = f"{count * 100 / base:.0f}%"
            txt = ("+" if approx else "") + num(count)
            html = (f"<span style='font-weight:700'>{txt}</span>"
                    f"&nbsp;&nbsp;<span style='color:{MUTED}'>{pct}</span>")
            if unread:
                html += f"&nbsp;&nbsp;<span style='color:{DANGER}'>●&nbsp;{num(unread)}</span>"
            val = QLabel(html)
            val.setToolTip(f"غير مقروء: {num(unread)}" if unread else "")
            self.grid.addWidget(val, i, 2)
            if query and count:
                b = kind(QPushButton(icon("mdi6.broom", ACCENT), " نضّف"), "ghost")
                b.setToolTip(f"راجع ونضّف: {query}")
                b.clicked.connect(lambda _=False, n=label, q=query: self.clean_requested.emit(n, q))
                self.grid.addWidget(b, i, 3)


class Dashboard(QWidget):
    refresh_requested = Signal()
    clean_requested = Signal(str, str)

    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        top.setContentsMargins(12, 4, 12, 4)
        self.updated = QLabel("")
        self.updated.setObjectName("muted")
        self.refresh_btn = kind(QPushButton(icon("mdi6.refresh", "white"), " تحديث الأرقام"), "primary")
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        top.addWidget(self.updated)
        top.addStretch()
        top.addWidget(self.refresh_btn)
        outer.addLayout(top)

        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)

        # empty state
        empty = QWidget()
        ev = QVBoxLayout(empty)
        ev.addStretch()
        ev.addWidget(badge("mdi6.chart-box-outline", ACCENT, ACCENT_SOFT, 96), 0, Qt.AlignHCenter)
        t = QLabel("لسه مفيش أرقام")
        t.setStyleSheet("font-size:16pt; font-weight:700;")
        t.setAlignment(Qt.AlignCenter)
        h = QLabel("سجّل دخول، وبعدين دوس «تحديث الأرقام» عشان تشوف إجمالي إيميلك وتصنيفه.")
        h.setObjectName("muted")
        h.setAlignment(Qt.AlignCenter)
        ev.addWidget(t)
        ev.addWidget(h)
        ev.addStretch()
        self.stack.addWidget(empty)

        # content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        body.setObjectName("page")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(12, 8, 12, 12)
        lay.setSpacing(16)
        scroll.setWidget(body)
        self.stack.addWidget(scroll)

        tiles = QGridLayout()
        tiles.setSpacing(16)
        self.t_total = Tile("إجمالي الرسايل", "mdi6.email-multiple-outline")
        self.t_inbox = Tile("في الوارد", "mdi6.inbox-outline")
        self.t_unread = Tile("غير مقروء في الوارد", "mdi6.email-alert-outline", DANGER, DANGER_SOFT)
        self.t_clutter = Tile("إعلانات + سوشيال", "mdi6.tag-multiple-outline", WARN, WARN_SOFT)
        for i, t in enumerate((self.t_total, self.t_inbox, self.t_unread, self.t_clutter)):
            tiles.addWidget(t, 0, i)
        lay.addLayout(tiles)

        row = QHBoxLayout()
        row.setSpacing(16)
        self.s_main = Section("التصنيف", "mdi6.shape-outline")
        self.s_age = Section("عمر الرسايل", "mdi6.calendar-clock-outline")
        self.s_main.clean_requested.connect(self.clean_requested.emit)
        legend = QLabel(f"<span style='color:{DANGER}'>●</span> عدد الرسايل المش مقروءة"
                        f"&nbsp;&nbsp;&nbsp;<span style='color:{WARN}'>▬</span> إعلانات وسوشيال")
        legend.setObjectName("hint")
        self.s_main.lay.insertWidget(2, legend)
        row.addWidget(self.s_main, 3)
        row.addWidget(self.s_age, 2)
        lay.addLayout(row)

        row2 = QHBoxLayout()
        row2.setSpacing(16)
        self.s_status = Section("الحالة", "mdi6.label-multiple-outline")
        self.s_senders = Section("أكتر المرسلين (آخر 500 رسالة)", "mdi6.account-group-outline")
        self.s_senders.clean_requested.connect(self.clean_requested.emit)
        row2.addWidget(self.s_status, 2)
        row2.addWidget(self.s_senders, 3)
        lay.addLayout(row2)
        lay.addStretch()

    def show_stats(self, st, senders, account, when=None):
        self.stack.setCurrentIndex(1)
        self.t_total.set(st["total"], f"{num(st['threads'])} محادثة" if st.get("threads") else "")
        self.t_inbox.set(st["inbox"])
        pct = f"{st['unread'] * 100 / st['inbox']:.0f}% من الوارد" if st["inbox"] else ""
        self.t_unread.set(st["unread"], pct)
        cl_pct = f"{st['clutter'] * 100 / st['total']:.0f}% من الإجمالي" if st["total"] else ""
        self.t_clutter.set(st["clutter"], cl_pct, st.get("clutter_label"))
        sections = st["sections"]
        self.s_main.set_rows(sections[0][1], title=sections[0][0],
                             highlight=("category:promotions", "category:social"))
        if len(sections) > 1:
            self.s_status.show()
            self.s_status.set_rows(sections[1][1], total=st["total"], title=sections[1][0])
        else:
            self.s_status.hide()
        self.s_age.set_rows([(lbl, n, 0, None, more) for lbl, n, more in st["age"]],
                            title=st.get("age_title", "عمر الرسايل"))
        self.s_senders.set_rows(
            [((name or addr)[:40], c, 0, f"from:{addr}") for name, addr, c in senders[:10]])
        when = when or datetime.now()
        self.updated.setText(f"آخر تحديث: {when:%Y-%m-%d  %H:%M}")
