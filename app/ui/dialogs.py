"""Dialogs: account selection / sign-in, rule editor, review before cleaning."""
from collections import Counter
from datetime import datetime
from email.utils import parseaddr, parsedate_to_datetime

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QGridLayout, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QPushButton, QSpinBox,
                               QStackedWidget, QTableWidget, QTableWidgetItem, QTabWidget,
                               QVBoxLayout, QWidget)

from imap_service import PROVIDERS

from .components import (AnimatedNumber, Avatar, Card, IconBadge, Pill, SearchField, Toggle,
                         button, hbox, hline, label, vbox)
from .i18n import tr
from .style import icon, theme
from .tokens import SP

OTHER = "إيميل شركة / سيرفر تاني"   # key in PROVIDERS for custom servers


def _table(headers):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().setVisible(False)
    t.setShowGrid(False)
    t.setAlternatingRowColors(True)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.verticalHeader().setDefaultSectionSize(36)
    return t


# =================================================================== account
class AccountDialog(QDialog):
    """Step 1: choose provider tile. Step 2 (IMAP): email + app password."""

    def __init__(self, parent=None, current=None):
        super().__init__(parent)
        self.setWindowTitle(tr("acct.dlg_title"))
        self.setMinimumWidth(620)
        self.choice = None
        cur = current or {}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(SP["lg"], SP["lg"], SP["lg"], SP["md"])
        lay.setSpacing(SP["sm"])
        lay.addWidget(label(tr("acct.dlg_title"), "h2"))
        lay.addWidget(label(tr("acct.dlg_sub"), "muted", wrap=True))
        self.stack = QStackedWidget()
        lay.addWidget(self.stack, 1)

        # ---- step 1: provider tiles
        tiles = QWidget()
        g = QGridLayout(tiles)
        g.setContentsMargins(0, SP["xs"], 0, 0)
        g.setSpacing(SP["sm"])
        providers = [("gmail", "Gmail", tr("acct.gmail_desc"), True)]
        for name in PROVIDERS:
            if name == OTHER:
                continue
            providers.append((name, name, tr("acct.imap_desc"), True))
        providers.append((OTHER, tr("acct.other"), tr("acct.imap_desc"), True))
        providers.append(("outlook", "Outlook / Hotmail", tr("acct.outlook_desc"), False))
        for i, (key, title, desc, ok) in enumerate(providers):
            b = QPushButton()
            b.setProperty("variant", "tile")
            b.setEnabled(ok)
            b.setCursor(Qt.PointingHandCursor if ok else Qt.ForbiddenCursor)
            b.setMinimumHeight(64)
            b.setAccessibleName(f"{title} — {desc}")
            bl = QHBoxLayout(b)
            bl.setContentsMargins(SP["sm"], SP["xs"], SP["sm"], SP["xs"])
            bl.setSpacing(SP["sm"])
            bl.addWidget(Avatar("G" if key == "gmail" else title, 34))
            bl.addLayout(vbox(label(title, "h3"), label(desc, "caption"), spacing=0), 1)
            if not ok:
                b.setToolTip(tr("acct.outlook_note"))
            b.clicked.connect(lambda _=False, k=key: self._pick(k))
            g.addWidget(b, i // 3, i % 3)
        self.stack.addWidget(tiles)

        # ---- step 2: IMAP form
        form = QWidget()
        f = QVBoxLayout(form)
        f.setContentsMargins(0, SP["xs"], 0, 0)
        f.setSpacing(SP["xs"])
        self.prov_title = label("", "h3")
        f.addWidget(self.prov_title)
        self.email = QLineEdit(cur.get("email", ""))
        self.email.setPlaceholderText("name@example.com")
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("xxxx xxxx xxxx xxxx")
        self.host = QLineEdit(cur.get("host", ""))
        self.host.setPlaceholderText("imap.example.com")
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(int(cur.get("port") or 993))
        for w in (self.email, self.password, self.host):
            w.setLayoutDirection(Qt.LeftToRight)
        for lbl, w in ((tr("acct.email"), self.email), (tr("acct.password"), self.password)):
            w.setAccessibleName(lbl)
            f.addWidget(label(lbl, "caption"))
            f.addWidget(w)
        srv = QHBoxLayout()
        srv.addLayout(vbox(label(tr("acct.server"), "caption"), self.host, spacing=4), 3)
        srv.addLayout(vbox(label(tr("acct.port"), "caption"), self.port, spacing=4), 1)
        f.addLayout(srv)
        self.remember = Toggle(True, tr("acct.remember"))
        f.addLayout(hbox(self.remember, label(tr("acct.remember"), "caption"), None))
        hint = Card(kind="muted", padding=SP["sm"], spacing=2)
        self.hint = label("", "caption", wrap=True)
        hint.lay.addWidget(self.hint)
        f.addWidget(hint)
        self.err = label("", "danger", wrap=True)
        f.addWidget(self.err)
        f.addStretch()
        self.stack.addWidget(form)

        row = QHBoxLayout()
        self.back = button(tr("back"), "mdi6.arrow-left" if not self.isRightToLeft() else "mdi6.arrow-right", "ghost")
        self.back.clicked.connect(lambda: self._show(0))
        cancel = button(tr("cancel"))
        cancel.clicked.connect(self.reject)
        self.go = button(tr("acct.continue"), None, "primary")
        self.go.clicked.connect(self._submit)
        row.addWidget(self.back)
        row.addStretch()
        row.addWidget(cancel)
        row.addWidget(self.go)
        lay.addLayout(row)
        self._show(0)

    def _show(self, i):
        self.stack.setCurrentIndex(i)
        self.back.setVisible(i == 1)
        self.go.setVisible(i == 1)

    def _pick(self, key):
        self.choice = key
        if key == "gmail":
            self.accept()
            return
        host, port, how = PROVIDERS[key]
        self.prov_title.setText(tr("acct.other") if key == OTHER else key)
        if host:
            self.host.setText(host)
            self.port.setValue(port)
        self.hint.setText(f"{tr('acct.how')}\n{how}\n{tr('acct.need_2fa')}")
        self.err.setText("")
        self._show(1)
        self.email.setFocus()

    def _submit(self):
        if not (self.email.text().strip() and self.password.text().strip() and self.host.text().strip()):
            self.err.setText(tr("acct.missing"))
            return
        self.accept()

    def result_account(self):
        if self.choice == "gmail":
            return {"type": "gmail"}, None, False
        acc = {"type": "imap", "provider": self.choice, "email": self.email.text().strip(),
               "host": self.host.text().strip(), "port": self.port.value()}
        return acc, self.password.text().replace(" ", ""), self.remember.isChecked()


# =================================================================== rule editor
class RuleDialog(QDialog):
    def __init__(self, parent=None, name="", query=""):
        super().__init__(parent)
        self.setWindowTitle(tr("rule.dlg_title"))
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(SP["lg"], SP["lg"], SP["lg"], SP["md"])
        lay.setSpacing(SP["xs"])
        lay.addWidget(label(tr("rule.dlg_title"), "h2"))
        self.name = QLineEdit(name)
        self.query = QLineEdit(query)
        self.query.setLayoutDirection(Qt.LeftToRight)
        self.query.setPlaceholderText("from:example.com older_than:30d")
        for lbl, w in ((tr("rule.name"), self.name), (tr("rule.query"), self.query)):
            w.setAccessibleName(lbl)
            lay.addWidget(label(lbl, "caption"))
            lay.addWidget(w)
        h = label(tr("rule.hint"), "caption", wrap=True)
        lay.addWidget(h)
        lay.addSpacing(SP["xs"])
        row = QHBoxLayout()
        row.addStretch()
        c = button(tr("cancel"))
        c.clicked.connect(self.reject)
        self.ok = button(tr("save"), "mdi6.check", "primary")
        self.ok.clicked.connect(self.accept)
        row.addWidget(c)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.name.textChanged.connect(self._valid)
        self.query.textChanged.connect(self._valid)
        self._valid()

    def _valid(self):
        self.ok.setEnabled(bool(self.name.text().strip() and self.query.text().strip()))


# =================================================================== review before cleaning
class ReviewDialog(QDialog):
    """Shows exactly what will move to Trash; lets the user untick messages or whole senders."""

    def __init__(self, parent, items, protect, report_only=False, export=None):
        super().__init__(parent)
        self.setWindowTitle(tr("review.title"))
        self.setAccessibleName(tr("review.title"))
        self.items, self.protect, self.report_only, self.export = items, protect, report_only, export
        self.rows = []  # (id, rule, date, name, addr, subject)
        for mid, rule, h in items:
            n, a = parseaddr(h.get("From", ""))
            try:
                d = parsedate_to_datetime(h.get("Date", "")).replace(tzinfo=None)
            except Exception:
                d = None
            self.rows.append((mid, rule, d, n or a, a.lower(), h.get("Subject", "")))
        self.rows.sort(key=lambda r: r[2] or datetime.min, reverse=True)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(SP["lg"], SP["lg"], SP["lg"], SP["md"])
        lay.setSpacing(SP["sm"])
        head = QHBoxLayout()
        head.setSpacing(SP["sm"])
        head.addWidget(IconBadge("mdi6.broom" if not report_only else "mdi6.file-document-outline",
                                 "primary", 44, round_=True))
        self.title = label("", "h2")
        self.safe = label(tr("review.safe"), "caption", wrap=True)
        head.addLayout(vbox(self.title, self.safe, spacing=2), 1)
        self.excl = Pill("", "neutral")
        head.addWidget(self.excl, 0, Qt.AlignTop)
        lay.addLayout(head)

        tabs = QTabWidget()
        lay.addWidget(tabs, 1)

        # summary tab
        sw = QWidget()
        sl = QHBoxLayout(sw)
        sl.setContentsMargins(0, SP["xs"], 0, 0)
        sl.setSpacing(SP["md"])
        left = Card(padding=SP["sm"])
        left.lay.addWidget(label(tr("review.by_rule"), "h3"))
        self.rule_table = _table([tr("review.col_rule"), tr("review.col_count")])
        self.rule_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        left.lay.addWidget(self.rule_table)
        dates = [r[2] for r in self.rows if r[2]]
        if dates:
            left.lay.addWidget(label(tr("review.range", a=f"{min(dates):%Y-%m-%d}", b=f"{max(dates):%Y-%m-%d}"),
                                     "caption"))
        right = Card(padding=SP["sm"])
        right.lay.addWidget(label(tr("review.senders"), "h3"))
        counts = Counter(r[4] for r in self.rows)
        names = {}
        for r in self.rows:
            names.setdefault(r[4], r[3])
        self.sender_table = _table(["", tr("review.col_sender"), tr("review.col_email"), tr("review.col_count")])
        hh = self.sender_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Fixed)
        self.sender_table.setColumnWidth(0, 40)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        self.sender_table.setRowCount(len(counts))
        for i, (addr, c) in enumerate(counts.most_common()):
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
            chk.setCheckState(Qt.Checked)
            chk.setData(Qt.UserRole, addr)
            self.sender_table.setItem(i, 0, chk)
            self.sender_table.setItem(i, 1, QTableWidgetItem(names.get(addr) or addr))
            a = QTableWidgetItem(addr)
            a.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.sender_table.setItem(i, 2, a)
            ci = QTableWidgetItem()
            ci.setData(Qt.DisplayRole, c)
            self.sender_table.setItem(i, 3, ci)
        self.sender_table.itemChanged.connect(self._sender_toggled)
        right.lay.addWidget(self.sender_table)
        sl.addWidget(left, 2)
        sl.addWidget(right, 3)
        tabs.addTab(sw, icon("mdi6.chart-donut", "muted"), tr("review.tab_summary"))

        # messages tab
        mw = QWidget()
        ml = QVBoxLayout(mw)
        ml.setContentsMargins(0, SP["xs"], 0, 0)
        tb = QHBoxLayout()
        self.search = SearchField(tr("review.search"))
        self.search.textChanged.connect(self._filter)
        a_all = button(tr("review.all"), "mdi6.checkbox-multiple-marked-outline", "ghost")
        a_none = button(tr("review.none"), "mdi6.checkbox-multiple-blank-outline", "ghost")
        a_all.clicked.connect(lambda: self._set_visible(True))
        a_none.clicked.connect(lambda: self._set_visible(False))
        tb.addWidget(self.search, 1)
        tb.addWidget(a_all)
        tb.addWidget(a_none)
        ml.addLayout(tb)
        self.msg_table = _table([tr("review.col_date"), tr("review.col_sender"), tr("review.col_subject"),
                                 tr("review.col_rule")])
        hh = self.msg_table.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        self.msg_table.setRowCount(len(self.rows))
        for r, (mid, rule, d, n, a, s) in enumerate(self.rows):
            it = QTableWidgetItem(f"{d:%Y-%m-%d}" if d else "")
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
            it.setCheckState(Qt.Checked)
            it.setData(Qt.UserRole, mid)
            self.msg_table.setItem(r, 0, it)
            sender = QTableWidgetItem(n)
            sender.setToolTip(a)
            self.msg_table.setItem(r, 1, sender)
            self.msg_table.setItem(r, 2, QTableWidgetItem(s))
            self.msg_table.setItem(r, 3, QTableWidgetItem(rule))
        self.msg_table.setColumnWidth(0, 120)
        self.msg_table.setColumnWidth(1, 200)
        self.msg_table.itemChanged.connect(lambda *_: self.refresh_counts())
        ml.addWidget(self.msg_table)
        tabs.addTab(mw, icon("mdi6.email-outline", "muted"), tr("review.tab_messages", n=len(self.rows)))

        # footer
        row = QHBoxLayout()
        if export:
            ex = button(tr("review.excel"), "mdi6.microsoft-excel", "link", "primary")
            ex.clicked.connect(lambda: self.export(self._selected_items(), self.protect))
            row.addWidget(ex)
        row.addStretch()
        cancel = button(tr("close") if report_only else tr("cancel"))
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        self.ok_btn = button("", "mdi6.delete-outline", "danger")
        self.ok_btn.clicked.connect(self.accept)
        if not report_only:
            row.addWidget(self.ok_btn)
        lay.addLayout(row)
        cancel.setDefault(True)
        self.refresh_counts()
        self.resize(1040, 660)

    def selected_ids(self):
        t = self.msg_table
        return [t.item(r, 0).data(Qt.UserRole) for r in range(t.rowCount())
                if t.item(r, 0).checkState() == Qt.Checked]

    def _selected_items(self):
        chosen = set(self.selected_ids())
        return [(rule, h) for mid, rule, h in self.items if mid in chosen]

    def refresh_counts(self):
        chosen = set(self.selected_ids())
        per = Counter(rule for mid, rule, *_ in self.rows if mid in chosen)
        self.rule_table.setRowCount(len(per))
        for r, (rule, c) in enumerate(per.most_common()):
            self.rule_table.setItem(r, 0, QTableWidgetItem(rule))
            ci = QTableWidgetItem()
            ci.setData(Qt.DisplayRole, c)
            self.rule_table.setItem(r, 1, ci)
        n, total = len(chosen), len(self.rows)
        self.title.setText(tr("review.summary_title", n=n) if self.report_only else tr("review.will_move", n=n))
        self.excl.setVisible(n != total)
        self.excl.setText(tr("review.excluded", n=total - n))
        self.ok_btn.setText(tr("review.move", n=n))
        self.ok_btn.setEnabled(n > 0)

    def _sender_toggled(self, item):
        if item.column() != 0:
            return
        addr, on = item.data(Qt.UserRole), item.checkState() == Qt.Checked
        t = self.msg_table
        t.blockSignals(True)
        for r in range(t.rowCount()):
            if self.rows[r][4] == addr:
                t.item(r, 0).setCheckState(Qt.Checked if on else Qt.Unchecked)
        t.blockSignals(False)
        self.refresh_counts()

    def _filter(self, text):
        q = text.strip().lower()
        for r, row in enumerate(self.rows):
            self.msg_table.setRowHidden(r, bool(q) and q not in f"{row[3]} {row[4]} {row[5]}".lower())

    def _set_visible(self, on):
        t = self.msg_table
        t.blockSignals(True)
        for r in range(t.rowCount()):
            if not t.isRowHidden(r):
                t.item(r, 0).setCheckState(Qt.Checked if on else Qt.Unchecked)
        t.blockSignals(False)
        self.refresh_counts()
