"""Email dashboard tab: totals, categories, age and top senders."""
from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget)

PALETTE = ["#2E86DE", "#E67E22", "#8E44AD", "#16A085", "#C0392B",
           "#7F8C8D", "#27AE60", "#D35400", "#2C3E50", "#F1C40F"]


def num(n):
    return f"{n:,}"


class Tile(QFrame):
    def __init__(self, title, color):
        super().__init__()
        self.setObjectName("tile")
        self.setStyleSheet(
            f"#tile {{ background:white; border:1px solid #E2E8F0; border-radius:12px;"
            f" border-top:4px solid {color}; }}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        self.value = QLabel("—")
        self.value.setStyleSheet(f"font-size:26px; font-weight:bold; color:{color}")
        self.title = QLabel(title)
        self.title.setStyleSheet("color:#475569; font-weight:600")
        self.sub = QLabel("")
        self.sub.setStyleSheet("color:#888; font-size:11px")
        for w in (self.value, self.title, self.sub):
            lay.addWidget(w)

    def set(self, value, sub="", title=None):
        self.value.setText(num(value) if isinstance(value, int) else str(value))
        self.sub.setText(sub)
        if title:
            self.title.setText(title)


class Bar(QWidget):
    """A single horizontal bar, painted (no chart library needed)."""

    def __init__(self, fraction, color):
        super().__init__()
        self.fraction, self.color = max(0.0, min(fraction, 1.0)), QColor(color)
        self.setMinimumHeight(18)
        self.setMinimumWidth(120)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(0, 3, 0, -3)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#eef1f5"))
        p.drawRoundedRect(r, 4, 4)
        w = int(r.width() * self.fraction)
        if w > 0:
            fill = r.adjusted(r.width() - w, 0, 0, 0) if self.isRightToLeft() \
                else r.adjusted(0, 0, w - r.width(), 0)
            p.setBrush(self.color)
            p.drawRoundedRect(fill, 4, 4)


class Section(QFrame):
    clean_requested = Signal(str, str)  # name, query

    def __init__(self, title):
        super().__init__()
        self.setObjectName("sec")
        self.setStyleSheet("#sec { background:white; border:1px solid #E2E8F0; border-radius:12px; }")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(14, 10, 14, 10)
        self.head = QLabel(title)
        self.head.setStyleSheet("font-weight:bold; font-size:14px")
        self.lay.addWidget(self.head)
        self.grid = QGridLayout()
        self.grid.setColumnStretch(1, 1)
        self.lay.addLayout(self.grid)
        self.lay.addStretch()

    def set_rows(self, rows, total=None, title=None):
        """rows: list of (label, count, unread, query|None[, approx])."""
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
            color = PALETTE[i % len(PALETTE)]
            name = QLabel(label)
            name.setMinimumWidth(150)
            self.grid.addWidget(name, i, 0)
            self.grid.addWidget(Bar(count / top, color), i, 1)
            pct = f"{count * 100 / base:.0f}%" if base else ""
            txt = ("+" if approx else "") + num(count)
            val = QLabel(f"<b>{txt}</b>  <span style='color:#888'>{pct}</span>")
            val.setMinimumWidth(110)
            if unread:
                val.setToolTip(f"غير مقروء: {num(unread)}")
                val.setText(val.text() + f"  <span style='color:#C0392B'>●{num(unread)}</span>")
            self.grid.addWidget(val, i, 2)
            if query and count:
                b = QPushButton("نضّف")
                b.setProperty("kind", "small")
                b.setToolTip(f"راجع ونضّف: {query}")
                b.clicked.connect(lambda _=False, n=label, q=query: self.clean_requested.emit(n, q))
                self.grid.addWidget(b, i, 3)


class Dashboard(QWidget):
    refresh_requested = Signal()
    clean_requested = Signal(str, str)

    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        top = QHBoxLayout()
        self.updated = QLabel("سجّل دخول، وبعدين دوس «تحديث الأرقام» عشان تشوف إيميلك.")
        self.updated.setStyleSheet("color:#64748B")
        self.refresh_btn = QPushButton("  تحديث الأرقام")
        self.refresh_btn.setProperty("kind", "primary")
        try:
            from theme import icon
            self.refresh_btn.setIcon(icon("mdi6.refresh", "white"))
        except Exception:
            pass
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        top.addWidget(self.updated)
        top.addStretch()
        top.addWidget(self.refresh_btn)
        outer.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body.setObjectName("body")
        body.setStyleSheet("#body { background:#F1F5F9; }")
        lay = QVBoxLayout(body)
        scroll.setWidget(body)
        outer.addWidget(scroll)

        tiles = QHBoxLayout()
        self.t_total = Tile("إجمالي الرسايل", "#2E86DE")
        self.t_inbox = Tile("في الوارد", "#16A085")
        self.t_unread = Tile("غير مقروء في الوارد", "#C0392B")
        self.t_clutter = Tile("إعلانات + سوشيال", "#E67E22")
        for t in (self.t_total, self.t_inbox, self.t_unread, self.t_clutter):
            tiles.addWidget(t)
        lay.addLayout(tiles)

        row = QHBoxLayout()
        self.s_main = Section("التصنيف")
        self.s_age = Section("عمر الرسايل")
        self.s_main.clean_requested.connect(self.clean_requested.emit)
        row.addWidget(self.s_main, 3)
        row.addWidget(self.s_age, 2)
        lay.addLayout(row)

        row2 = QHBoxLayout()
        self.s_status = Section("الحالة")
        self.s_senders = Section("أكتر 10 مرسلين (من آخر 500 رسالة)")
        self.s_senders.clean_requested.connect(self.clean_requested.emit)
        row2.addWidget(self.s_status, 2)
        row2.addWidget(self.s_senders, 3)
        lay.addLayout(row2)
        lay.addStretch()

    def show_stats(self, st, senders, account, when=None):
        self.t_total.set(st["total"], f"{num(st['threads'])} محادثة" if st.get("threads") else "")
        self.t_inbox.set(st["inbox"])
        pct = f"{st['unread'] * 100 / st['inbox']:.0f}% من الوارد" if st["inbox"] else ""
        self.t_unread.set(st["unread"], pct)
        cl_pct = f"{st['clutter'] * 100 / st['total']:.0f}% من الإجمالي" if st["total"] else ""
        self.t_clutter.set(st["clutter"], cl_pct, st.get("clutter_label"))
        sections = st["sections"]
        self.s_main.set_rows(sections[0][1], title=sections[0][0])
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
        self.updated.setText(f"{account} — آخر تحديث {when:%Y-%m-%d %H:%M}  (بيتحدّث بس لما تدوس تحديث)")
