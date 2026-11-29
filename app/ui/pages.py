"""Screens. Pages only render data and emit signals; MainWindow owns the logic."""
import re
from datetime import datetime

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFrame, QGridLayout,
                               QHBoxLayout, QHeaderView, QLabel, QMenu, QScrollArea,
                               QSizePolicy, QSpinBox, QStackedWidget, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from version import (APP_NAME_AR, APP_NAME_EN, PRIVACY_URL, PUBLISHER, SUPPORT_EMAIL,
                     VERSION, WEBSITE_URL)

from . import i18n
from .components import (AnimatedNumber, Avatar, Bar, Card, ChipInput, EmptyState,
                         IconBadge, Pill, SearchField, SectionCard, Segmented, Skeleton,
                         StatCard, Toggle, button, hbox, hline, label, setp, skeleton_card,
                         vbox)
from .i18n import tr, tr_label
from .style import asset, icon, theme
from .tokens import SP


def scroll(widget):
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setFrameShape(QFrame.NoFrame)
    s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    s.setWidget(widget)
    return s


def page_body():
    w = QWidget()
    w.setObjectName("page")
    lay = QVBoxLayout(w)
    lay.setContentsMargins(SP["lg"], SP["xs"], SP["lg"], SP["lg"])
    lay.setSpacing(SP["md"])
    return w, lay


def clear(layout):
    """Remove everything from a layout immediately (no ghost widgets until deleteLater runs)."""
    while layout.count():
        it = layout.takeAt(0)
        w = it.widget()
        if w:
            w.hide()
            w.setParent(None)
            w.deleteLater()
        elif it.layout():
            clear(it.layout())


def ltr_label(text, role="caption"):
    lb = label(text, role)
    lb.setLayoutDirection(Qt.LeftToRight)
    lb.setAlignment(Qt.AlignLeft | Qt.AlignVCenter if not i18n.is_rtl() else Qt.AlignRight | Qt.AlignVCenter)
    return lb


def rule_icon(query):
    q = query.lower()
    for key, ic in (("category:promotions", "mdi6.tag-multiple-outline"),
                    ("category:social", "mdi6.account-group-outline"),
                    ("category:forums", "mdi6.forum-outline"),
                    ("category:updates", "mdi6.bell-outline"),
                    ("jobalert", "mdi6.briefcase-outline"),
                    ("from:", "mdi6.account-outline"),
                    ("subject:", "mdi6.format-text"),
                    ("older_than", "mdi6.calendar-clock-outline")):
        if key in q:
            return ic
    return "mdi6.filter-variant"


# =================================================================== dashboard
class DashboardPage(QWidget):
    refresh = Signal()
    clean = Signal(str, str)  # name, query

    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        bar = hbox(margins=(SP["lg"], 0, SP["lg"], SP["xs"]))
        self.updated = label("", "caption")
        self.refresh_btn = button(tr("dash.refresh"), "mdi6.refresh", "primary")
        self.refresh_btn.clicked.connect(self.refresh.emit)
        bar.addWidget(self.updated)
        bar.addStretch()
        bar.addWidget(self.refresh_btn)
        outer.addLayout(bar)
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)
        self.stack.addWidget(EmptyState("mdi6.chart-box-outline", tr("dash.empty_title"), tr("dash.empty_body")))
        self.stack.addWidget(self._skeleton())
        body, self.lay = page_body()
        self.stack.addWidget(scroll(body))

    def _skeleton(self):
        w, lay = page_body()
        g = QGridLayout()
        g.setSpacing(SP["md"])
        for i in range(4):
            c = Card()
            c.lay.addWidget(Skeleton(12, width=110))
            c.lay.addWidget(Skeleton(28, width=140))
            c.lay.addWidget(Skeleton(10, width=90))
            g.addWidget(c, 0, i)
        lay.addLayout(g)
        row = hbox(spacing=SP["md"])
        row.addWidget(skeleton_card(6), 3)
        row.addWidget(skeleton_card(5), 2)
        lay.addLayout(row)
        lay.addWidget(skeleton_card(4))
        lay.addStretch()
        return w

    def show_empty(self):
        self.stack.setCurrentIndex(0)

    def show_loading(self):
        self.stack.setCurrentIndex(1)

    def show_stats(self, st, senders, when):
        clear(self.lay)
        self.updated.setText(tr("dash.updated", t=when.strftime("%Y-%m-%d  %H:%M")))
        g = QGridLayout()
        g.setSpacing(SP["md"])
        total, inbox, unread = st["total"], st["inbox"], st["unread"]
        cards = [
            (tr("dash.total"), "mdi6.email-multiple-outline", "primary", total,
             tr("dash.threads", n=st["threads"]) if st.get("threads") else ""),
            (tr("dash.inbox"), "mdi6.inbox-outline", "accent", inbox, ""),
            (tr("dash.unread"), "mdi6.email-alert-outline", "danger", unread,
             tr("dash.unread_pct", p=round(unread * 100 / inbox)) if inbox else ""),
            (tr_label(st.get("clutter_label") or "dash.clutter"), "mdi6.tag-multiple-outline", "warning",
             st["clutter"], tr("dash.clutter_pct", p=round(st["clutter"] * 100 / total)) if total else ""),
        ]
        for i, (t, ic, tone, v, sub) in enumerate(cards):
            c = StatCard(t, ic, tone)
            c.set(v, sub)
            g.addWidget(c, 0, i)
        self.lay.addLayout(g)

        sections = st["sections"]
        row = hbox(spacing=SP["md"])
        main = self._bars(tr_label(sections[0][0]), "mdi6.shape-outline", sections[0][1],
                          highlight=("category:promotions", "category:social"), legend=True)
        age = self._bars(tr_label(st.get("age_title", "dash.age_all")), "mdi6.calendar-clock-outline",
                         [(lbl, n, 0, None, more) for lbl, n, more in st["age"]])
        row.addWidget(main, 3)
        row.addWidget(age, 2)
        self.lay.addLayout(row)

        row2 = hbox(spacing=SP["md"])
        if len(sections) > 1:
            row2.addWidget(self._bars(tr_label(sections[1][0]), "mdi6.label-multiple-outline",
                                      sections[1][1], total=total), 2)
        row2.addWidget(self._senders(senders), 3)
        self.lay.addLayout(row2)
        self.lay.addStretch()
        self.stack.setCurrentIndex(2)

    def _bars(self, title, ic, rows, total=None, highlight=(), legend=False):
        card = SectionCard(title, ic)
        grid = QGridLayout()
        grid.setHorizontalSpacing(SP["sm"])
        grid.setVerticalSpacing(SP["xs"])
        grid.setColumnStretch(1, 1)
        top = max([r[1] for r in rows] + [1])
        base = total or sum(r[1] for r in rows) or 1
        for i, row in enumerate(rows):
            lbl, count, unread, query = row[:4]
            more = row[4] if len(row) > 4 else False
            name = label(tr_label(lbl))
            name.setMinimumWidth(96)
            grid.addWidget(name, i, 0)
            grid.addWidget(Bar(count / top, "warning" if query in highlight else "primary"), i, 1)
            n = label(("+" if more else "") + f"{count:,}")
            n.setStyleSheet("font-weight:600")
            n.setAlignment(Qt.AlignVCenter | (Qt.AlignLeft if i18n.is_rtl() else Qt.AlignRight))
            grid.addWidget(n, i, 2)
            grid.addWidget(label(f"{count * 100 / base:.0f}%", "caption"), i, 3)
            if unread:
                u = label(f"● {unread:,}", "danger")
                u.setToolTip(f"{tr('dash.unread_legend')}: {unread:,}")
                grid.addWidget(u, i, 4)
            if query and count:
                b = button(tr("dash.clean"), "mdi6.broom", "link", "primary")
                b.clicked.connect(lambda _=False, n_=tr_label(lbl), q=query: self.clean.emit(n_, q))
                grid.addWidget(b, i, 5)
        card.lay.addLayout(grid)
        if legend:
            p = theme.palette()
            lg = label(f"<span style='color:{p.danger}'>●</span> {tr('dash.unread_legend')}"
                       f"&nbsp;&nbsp;&nbsp;<span style='color:{p.warning}'>▬</span> {tr('dash.clutter_legend')}",
                       "caption", rich=True)
            card.lay.addWidget(lg)
        card.lay.addStretch()
        return card

    def _senders(self, senders):
        card = SectionCard(tr("dash.top_senders"), "mdi6.account-group-outline", tr("dash.top_hint"))
        top = max([c for _, _, c in senders[:8]] + [1])
        grid = QGridLayout()
        grid.setHorizontalSpacing(SP["sm"])
        grid.setVerticalSpacing(SP["xs"])
        grid.setColumnStretch(2, 1)
        for i, (name, addr, c) in enumerate(senders[:8]):
            grid.addWidget(Avatar(name or addr, 26), i, 0)
            n = label((name or addr)[:28])
            n.setToolTip(addr)
            n.setMinimumWidth(110)
            grid.addWidget(n, i, 1)
            grid.addWidget(Bar(c / top), i, 2)
            v = label(f"{c:,}")
            v.setStyleSheet("font-weight:600")
            grid.addWidget(v, i, 3)
            b = button(tr("dash.clean"), "mdi6.broom", "link", "primary")
            b.clicked.connect(lambda _=False, a=addr: self.clean.emit(a, f"from:{a}"))
            grid.addWidget(b, i, 4)
        card.lay.addLayout(grid)
        card.lay.addStretch()
        return card


# =================================================================== cleaning center
class RuleCard(QFrame):
    clicked = Signal(str)
    toggled = Signal(str, bool)
    action = Signal(str, str)  # rule id, action

    def __init__(self, r, selected=False):
        super().__init__()
        self.rid = r["id"]
        self.setProperty("card", "selected" if selected else "hover")
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(r["title"])
        lay = QHBoxLayout(self)
        lay.setContentsMargins(SP["md"], SP["sm"], SP["sm"], SP["sm"])
        lay.setSpacing(SP["sm"])
        tone = "primary" if r["supported"] else "accent"
        badge = IconBadge(rule_icon(r["query"]), tone if r["enabled"] else "accent", 38)
        lay.addWidget(badge)
        col = QVBoxLayout()
        col.setSpacing(2)
        title = label(r["title"], "h3")
        if not r["supported"] or not r["enabled"]:
            title.setProperty("role", "muted")
            title.setStyleSheet("font-weight:600")
        q = ltr_label(r["query"])
        q.setToolTip(r["query"])
        q.setMaximumWidth(520)
        q.setText(q.fontMetrics().elidedText(r["query"], Qt.ElideRight, 480))
        col.addWidget(title)
        col.addWidget(q)
        lay.addLayout(col, 1)
        if not r["supported"]:
            p = Pill(tr("clean.gmail_only"), "warning")
            p.setToolTip(tr("clean.unsupported_tip"))
            lay.addWidget(p)
        elif r["count"] is None:
            lay.addWidget(Pill(tr("clean.not_scanned"), "neutral"))
        else:
            lay.addWidget(Pill(tr("clean.matches", n=r["count"]), "primary" if r["count"] else "success"))
        tg = Toggle(r["enabled"], r["title"])
        tg.setEnabled(r["supported"])
        tg.toggled.connect(lambda on: self.toggled.emit(self.rid, on))
        lay.addWidget(tg)
        more = button("", "mdi6.dots-horizontal", "icon", "muted", tooltip=tr("edit"))
        menu = QMenu(more)
        menu.addAction(icon("mdi6.eye-outline", "text"), tr("clean.preview"), lambda: self.action.emit(self.rid, "preview"))
        menu.addAction(icon("mdi6.pencil-outline", "text"), tr("edit"), lambda: self.action.emit(self.rid, "edit"))
        menu.addSeparator()
        menu.addAction(icon("mdi6.delete-outline", "danger"), tr("delete"), lambda: self.action.emit(self.rid, "delete"))
        more.setMenu(menu)
        more.setStyleSheet("QPushButton::menu-indicator { image: none; width: 0; }")
        lay.addWidget(more)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.rid)
        super().mouseReleaseEvent(e)


class CleanPage(QWidget):
    scan = Signal()
    review = Signal(bool)      # report_only
    undo = Signal()
    add_rule = Signal()
    rule_action = Signal(str, str)
    rule_toggled = Signal(str, bool)
    preview = Signal(str)
    view_changed = Signal(str)

    def __init__(self, view="cards"):
        super().__init__()
        self.rows, self.selected, self.view = [], None, view
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        body, lay = page_body()
        outer.addWidget(body, 1)

        # summary
        g = QGridLayout()
        g.setSpacing(SP["md"])
        self.s_active = StatCard(tr("clean.sum_active"), "mdi6.toggle-switch-outline", "primary")
        self.s_match = StatCard(tr("clean.sum_matching"), "mdi6.email-search-outline", "accent")
        self.s_last = StatCard(tr("clean.sum_last"), "mdi6.clock-outline", "success")
        for i, c in enumerate((self.s_active, self.s_match, self.s_last)):
            g.addWidget(c, 0, i)
        lay.addLayout(g)

        # toolbar
        tb = hbox(spacing=SP["xs"])
        self.search = SearchField(tr("clean.search"))
        self.search.textChanged.connect(self.render)
        self.filter = Segmented([("all", tr("clean.f_all"), None), ("on", tr("clean.f_on"), None),
                                 ("off", tr("clean.f_off"), None), ("unsupported", tr("clean.f_unsupported"), None)])
        self.filter.changed.connect(lambda _: self.render())
        self.sort = QComboBox()
        self.sort.addItem(tr("clean.sort_name"), "name")
        self.sort.addItem(tr("clean.sort_count"), "count")
        self.sort.setAccessibleName(tr("clean.sort_name"))
        self.sort.currentIndexChanged.connect(lambda _: self.render())
        self.viewsw = Segmented([("cards", tr("clean.view_cards"), "mdi6.view-agenda-outline"),
                                 ("table", tr("clean.view_table"), "mdi6.table")], view)
        self.viewsw.changed.connect(self._set_view)
        add = button(tr("clean.add_rule"), "mdi6.plus", None)
        add.clicked.connect(self.add_rule.emit)
        tb.addWidget(self.search, 1)
        tb.addWidget(self.filter)
        tb.addWidget(self.sort)
        tb.addWidget(self.viewsw)
        tb.addWidget(add)
        lay.addLayout(tb)

        # rules + preview
        main = hbox(spacing=SP["md"])
        self.views = QStackedWidget()
        cards_host = QWidget()
        self.cards_lay = QVBoxLayout(cards_host)
        self.cards_lay.setContentsMargins(6, 2, 6, 2)
        self.cards_lay.setSpacing(SP["xs"])
        self.views.addWidget(scroll(cards_host))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr("clean.col_on"), tr("clean.col_rule"),
                                              tr("clean.col_query"), tr("clean.col_count")])
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setDefaultSectionSize(40)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        hh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.itemSelectionChanged.connect(self._table_selected)
        self.table.itemChanged.connect(self._table_toggled)
        self.table.cellDoubleClicked.connect(lambda r, c: self.rule_action.emit(self._table_id(r), "edit"))
        self.views.addWidget(self.table)
        main.addWidget(self.views, 1)
        main.addWidget(self._preview_panel())
        lay.addLayout(main, 1)

        outer.addWidget(self._action_bar())
        self._set_view(view, emit=False)

    # ------------------------------------------------------------ preview panel
    def _preview_panel(self):
        self.pv = Card(padding=SP["md"])
        self.pv.setFixedWidth(330)
        self.pv_title = label(tr("clean.preview_title"), "h3")
        self.pv_sub = label("", "caption", wrap=True)
        self.pv.lay.addWidget(self.pv_title)
        self.pv.lay.addWidget(self.pv_sub)
        self.pv.lay.addWidget(hline())
        self.pv_stack = QStackedWidget()
        self.pv_stack.addWidget(EmptyState("mdi6.eye-outline", "", tr("clean.preview_empty")))
        sk = QWidget()
        skl = QVBoxLayout(sk)
        skl.setContentsMargins(0, 0, 0, 0)
        for _ in range(6):
            skl.addWidget(Skeleton(12, width=200))
            skl.addWidget(Skeleton(10))
            skl.addSpacing(6)
        skl.addStretch()
        self.pv_stack.addWidget(sk)
        host = QWidget()
        self.pv_list = QVBoxLayout(host)
        self.pv_list.setContentsMargins(0, 0, 0, 0)
        self.pv_list.setSpacing(SP["xs"])
        self.pv_stack.addWidget(scroll(host))
        self.pv.lay.addWidget(self.pv_stack, 1)
        self.pv_btn = button(tr("clean.preview"), "mdi6.eye-outline")
        self.pv_btn.clicked.connect(lambda: self.selected and self.preview.emit(self.selected))
        self.pv.lay.addWidget(self.pv_btn)
        return self.pv

    def set_preview_loading(self, title):
        self.pv_sub.setText(title)
        self.pv_stack.setCurrentIndex(1)

    def set_preview(self, title, rows):
        self.pv_sub.setText(title)
        clear(self.pv_list)
        if not rows:
            self.pv_list.addWidget(label(tr("clean.preview_none"), "muted"))
        else:
            self.pv_list.addWidget(label(tr("clean.preview_count", n=len(rows)), "caption"))
        from email.utils import parseaddr
        for h in rows:
            n, a = parseaddr(h.get("From", ""))
            item = QWidget()
            il = QHBoxLayout(item)
            il.setContentsMargins(0, 4, 0, 4)
            il.setSpacing(SP["xs"])
            il.addWidget(Avatar(n or a, 28), 0, Qt.AlignTop)
            col = QVBoxLayout()
            col.setSpacing(0)
            s1 = label((n or a)[:40])
            s1.setStyleSheet("font-weight:600")
            s2 = label(h.get("Subject", "")[:80], "caption", wrap=True)
            col.addWidget(s1)
            col.addWidget(s2)
            il.addLayout(col, 1)
            self.pv_list.addWidget(item)
        self.pv_list.addStretch()
        self.pv_stack.setCurrentIndex(2)

    def reset_preview(self):
        self.pv_sub.setText("")
        self.pv_stack.setCurrentIndex(0)

    # ------------------------------------------------------------ action bar
    def _action_bar(self):
        bar = QFrame()
        bar.setObjectName("actionBar")
        lay = hbox(spacing=SP["xs"], margins=(SP["lg"], SP["sm"], SP["lg"], SP["sm"]))
        bar.setLayout(lay)
        info_icon = QLabel()
        info_icon.setPixmap(icon("mdi6.shield-check-outline", "success").pixmap(QSize(18, 18)))
        self.info = label(tr("clean.next"), "caption", wrap=True)
        self.undo_btn = button(tr("clean.undo"), "mdi6.undo-variant", "ghost")
        self.scan_btn = button(tr("clean.scan"), "mdi6.magnify")
        self.prev_btn = button(tr("clean.preview"), "mdi6.eye-outline")
        self.summary_btn = button(tr("clean.summary_only"), "mdi6.file-document-outline")
        self.clean_btn = button(tr("clean.review"), "mdi6.broom", "primary")
        self.undo_btn.clicked.connect(self.undo.emit)
        self.scan_btn.clicked.connect(self.scan.emit)
        self.prev_btn.clicked.connect(lambda: self.selected and self.preview.emit(self.selected))
        self.summary_btn.clicked.connect(lambda: self.review.emit(True))
        self.clean_btn.clicked.connect(lambda: self.review.emit(False))
        lay.addWidget(info_icon)
        lay.addWidget(self.info, 1)
        for b in (self.undo_btn, self.scan_btn, self.prev_btn, self.summary_btn, self.clean_btn):
            lay.addWidget(b)
        return bar

    def action_buttons(self):
        return [self.undo_btn, self.scan_btn, self.prev_btn, self.summary_btn, self.clean_btn, self.pv_btn]

    # ------------------------------------------------------------ data
    def set_summary(self, active, total, unique, last, stale):
        self.s_active.set(active, tr("clean.sum_active_sub", n=total))
        if unique is None:
            self.s_match.value.set_value(None)
            self.s_match.sub.setText(tr("clean.needs_scan"))
        else:
            self.s_match.set(unique, tr("clean.needs_scan") if stale else tr("clean.sum_matching_sub"))
        self.s_last.value.setText(last.strftime("%H:%M") if last else tr("clean.never"))
        self.s_last.sub.setText(tr("clean.cached") if last else "")
        self.scan_btn.setText(tr("clean.rescan") if last else tr("clean.scan"))

    def set_rules(self, rows):
        self.rows = rows
        if self.selected and not any(r["id"] == self.selected for r in rows):
            self.selected = None
            self.reset_preview()
        self.render()

    def set_enabled_actions(self, has_undo, any_active):
        self.undo_btn.setEnabled(has_undo)
        for b in (self.scan_btn, self.summary_btn, self.clean_btn):
            b.setEnabled(any_active)
        self.prev_btn.setEnabled(bool(self.selected))
        self.pv_btn.setEnabled(bool(self.selected))

    def _visible_rows(self):
        q = self.search.text().strip().lower()
        f = self.filter.current
        rows = [r for r in self.rows
                if (not q or q in r["title"].lower() or q in r["query"].lower())
                and (f == "all" or (f == "on" and r["enabled"] and r["supported"])
                     or (f == "off" and not r["enabled"] and r["supported"])
                     or (f == "unsupported" and not r["supported"]))]
        if self.sort.currentData() == "count":
            rows.sort(key=lambda r: -(r["count"] or -1))
        else:
            rows.sort(key=lambda r: (not r["supported"], r["title"].lower()))
        return rows

    def render(self):
        rows = self._visible_rows()
        clear(self.cards_lay)
        if not rows:
            self.cards_lay.addWidget(EmptyState("mdi6.filter-off-outline", tr("clean.empty_search"), ""))
        for r in rows:
            c = RuleCard(r, r["id"] == self.selected)
            c.clicked.connect(self._select)
            c.toggled.connect(self.rule_toggled.emit)
            c.action.connect(self.rule_action.emit)
            self.cards_lay.addWidget(c)
        self.cards_lay.addStretch()
        t = self.table
        t.blockSignals(True)
        t.setRowCount(len(rows))
        for i, r in enumerate(rows):
            on = QTableWidgetItem()
            on.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | (Qt.ItemIsUserCheckable if r["supported"] else Qt.NoItemFlags))
            on.setCheckState(Qt.Checked if r["enabled"] else Qt.Unchecked)
            on.setData(Qt.UserRole, r["id"])
            t.setItem(i, 0, on)
            name = QTableWidgetItem(icon(rule_icon(r["query"]), "primary" if r["supported"] else "subtle"), r["title"])
            t.setItem(i, 1, name)
            qi = QTableWidgetItem(r["query"])
            qi.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            t.setItem(i, 2, qi)
            cnt = (tr("clean.gmail_only") if not r["supported"]
                   else tr("clean.not_scanned") if r["count"] is None else f"{r['count']:,}")
            ci = QTableWidgetItem(cnt)
            ci.setTextAlignment(Qt.AlignCenter)
            t.setItem(i, 3, ci)
            if not r["supported"]:
                for c in range(4):
                    t.item(i, c).setForeground(Qt.gray)
                    t.item(i, c).setToolTip(tr("clean.unsupported_tip"))
            if r["id"] == self.selected:
                t.selectRow(i)
        t.blockSignals(False)

    def _table_id(self, row):
        it = self.table.item(row, 0)
        return it.data(Qt.UserRole) if it else None

    def _table_toggled(self, item):
        if item.column() == 0:
            self.rule_toggled.emit(item.data(Qt.UserRole), item.checkState() == Qt.Checked)

    def _table_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if rows:
            self._select(self._table_id(rows[0].row()), rerender=False)

    def _select(self, rid, rerender=True):
        self.selected = rid
        r = next((x for x in self.rows if x["id"] == rid), None)
        self.pv_title.setText(r["title"] if r else tr("clean.preview_title"))
        self.prev_btn.setEnabled(bool(r))
        self.pv_btn.setEnabled(bool(r))
        if rerender:
            self.render()
        self.preview.emit(rid)

    def _set_view(self, view, emit=True):
        self.view = view
        self.views.setCurrentIndex(0 if view == "cards" else 1)
        if emit:
            self.view_changed.emit(view)


# =================================================================== senders
class SendersPage(QWidget):
    analyse = Signal(int)
    make_rule = Signal(list)
    protect = Signal(list)
    clean = Signal(list)

    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        body, lay = page_body()
        outer.addWidget(body, 1)
        tb = hbox(spacing=SP["xs"])
        tb.addWidget(label(tr("senders.scan_last"), "muted"))
        self.n = QSpinBox()
        self.n.setRange(100, 5000)
        self.n.setSingleStep(100)
        self.n.setValue(1000)
        self.n.setAccessibleName(tr("senders.scan_last"))
        tb.addWidget(self.n)
        tb.addWidget(label(tr("senders.messages"), "muted"))
        self.go = button(tr("senders.scan"), "mdi6.magnify", "primary")
        self.go.clicked.connect(lambda: self.analyse.emit(self.n.value()))
        tb.addWidget(self.go)
        tb.addStretch()
        self.search = SearchField(tr("senders.search"))
        self.search.textChanged.connect(self._filter)
        tb.addWidget(self.search)
        lay.addLayout(tb)

        self.stack = QStackedWidget()
        self.stack.addWidget(EmptyState("mdi6.account-search-outline", tr("senders.empty_title"),
                                        tr("senders.empty_body")))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["", tr("review.col_sender"), tr("review.col_email"),
                                              tr("review.col_count")])
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(44)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Fixed)
        self.table.setColumnWidth(0, 44)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        hh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.itemChanged.connect(lambda *_: self._update_sel())
        self.stack.addWidget(self.table)
        lay.addWidget(self.stack, 1)

        bar = QFrame()
        bar.setObjectName("actionBar")
        bl = hbox(spacing=SP["xs"], margins=(SP["lg"], SP["sm"], SP["lg"], SP["sm"]))
        bar.setLayout(bl)
        self.sel = label("", "muted")
        self.b_rule = button(tr("senders.make_rule"), "mdi6.playlist-plus")
        self.b_prot = button(tr("senders.protect"), "mdi6.shield-plus-outline")
        self.b_clean = button(tr("senders.clean"), "mdi6.broom", "primary")
        self.b_rule.clicked.connect(lambda: self.make_rule.emit(self.checked()))
        self.b_prot.clicked.connect(lambda: self.protect.emit(self.checked()))
        self.b_clean.clicked.connect(lambda: self.clean.emit(self.checked()))
        bl.addWidget(self.sel)
        bl.addStretch()
        for b in (self.b_rule, self.b_prot, self.b_clean):
            bl.addWidget(b)
        outer.addWidget(bar)
        self._update_sel()

    def action_buttons(self):
        return [self.go]

    def set_rows(self, rows):
        t = self.table
        t.blockSignals(True)
        t.setRowCount(len(rows))
        top = max([c for _, _, c in rows] + [1])
        for r, (name, addr, count) in enumerate(rows):
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
            chk.setCheckState(Qt.Unchecked)
            chk.setData(Qt.UserRole, addr)
            t.setItem(r, 0, chk)
            cell = QWidget()
            cl = QHBoxLayout(cell)
            cl.setContentsMargins(6, 0, 6, 0)
            cl.setSpacing(SP["xs"])
            cl.addWidget(Avatar(name or addr, 28))
            cl.addWidget(label(name or addr), 1)
            t.setItem(r, 1, QTableWidgetItem(name or addr))
            t.item(r, 1).setForeground(Qt.transparent)
            t.setCellWidget(r, 1, cell)
            a = QTableWidgetItem(addr)
            a.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            t.setItem(r, 2, a)
            cw = QWidget()
            cwl = QHBoxLayout(cw)
            cwl.setContentsMargins(6, 0, 10, 0)
            bar = Bar(count / top)
            bar.setFixedWidth(90)
            cwl.addWidget(bar)
            v = label(f"{count:,}")
            v.setStyleSheet("font-weight:600")
            cwl.addWidget(v)
            t.setItem(r, 3, QTableWidgetItem(""))
            t.setCellWidget(r, 3, cw)
        t.setColumnWidth(3, 150)
        t.blockSignals(False)
        self.stack.setCurrentIndex(1 if rows else 0)
        self._update_sel()

    def checked(self):
        t = self.table
        return [t.item(r, 0).data(Qt.UserRole) for r in range(t.rowCount())
                if t.item(r, 0).checkState() == Qt.Checked]

    def _update_sel(self):
        n = len(self.checked()) if self.table.rowCount() else 0
        self.sel.setText(tr("senders.selected", n=n))
        for b in (self.b_rule, self.b_prot, self.b_clean):
            b.setEnabled(n > 0)

    def _filter(self, text):
        q = text.strip().lower()
        for r in range(self.table.rowCount()):
            hay = (self.table.item(r, 1).text() + " " + self.table.item(r, 2).text()).lower()
            self.table.setRowHidden(r, bool(q) and q not in hay)


# =================================================================== protection
class ProtectPage(QWidget):
    save = Signal(dict)

    def __init__(self, protect):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        body, lay = page_body()
        outer.addWidget(scroll(body), 1)

        gen = SectionCard(tr("protect.general"), "mdi6.shield-half-full")
        self.t_star = Toggle(protect.get("starred", True), tr("protect.starred"))
        self.t_imp = Toggle(protect.get("important", False), tr("protect.important"))
        gen.lay.addLayout(self._row("mdi6.star-outline", tr("protect.starred"), tr("protect.starred_d"), self.t_star))
        gen.lay.addWidget(hline())
        gen.lay.addLayout(self._row("mdi6.label-variant-outline", tr("protect.important"), tr("protect.important_d"), self.t_imp))
        gen.lay.addWidget(hline())
        self.days = QSpinBox()
        self.days.setRange(0, 3650)
        self.days.setValue(int(protect.get("older_than_days", 0)))
        self.days.setSuffix(" " + tr("protect.days"))
        self.days.setAccessibleName(tr("protect.older"))
        gen.lay.addLayout(self._row("mdi6.calendar-clock-outline", tr("protect.older"), tr("protect.any"), self.days))
        lay.addWidget(gen)

        row = hbox(spacing=SP["md"])
        s = SectionCard(tr("protect.senders"), "mdi6.account-check-outline", tr("protect.senders_h"))
        self.senders = ChipInput(protect.get("senders", []), tr("protect.add_sender"), ltr=True)
        s.lay.addWidget(self.senders)
        s.lay.addStretch()
        k = SectionCard(tr("protect.keywords"), "mdi6.text-search", tr("protect.keywords_h"))
        self.keywords = ChipInput(protect.get("keywords", []), tr("protect.add_kw"))
        k.lay.addWidget(self.keywords)
        k.lay.addStretch()
        row.addWidget(s, 1)
        row.addWidget(k, 1)
        lay.addLayout(row)
        lay.addStretch()

        bar = QFrame()
        bar.setObjectName("actionBar")
        bl = hbox(spacing=SP["xs"], margins=(SP["lg"], SP["sm"], SP["lg"], SP["sm"]))
        bar.setLayout(bl)
        self.dirty = label("", "caption")
        self.save_btn = button(tr("protect.save"), "mdi6.content-save-outline", "primary")
        self.save_btn.clicked.connect(lambda: self.save.emit(self.value()))
        bl.addWidget(self.dirty)
        bl.addStretch()
        bl.addWidget(self.save_btn)
        outer.addWidget(bar)
        self._orig = self.value()
        for w in (self.t_star, self.t_imp):
            w.toggled.connect(self._changed)
        self.days.valueChanged.connect(self._changed)
        self.senders.changed.connect(self._changed)
        self.keywords.changed.connect(self._changed)
        self._changed()

    def _row(self, ic, title, desc, control):
        r = QHBoxLayout()
        r.setSpacing(SP["sm"])
        lb = QLabel()
        lb.setPixmap(icon(ic, "muted").pixmap(QSize(18, 18)))
        r.addWidget(lb)
        col = vbox(label(title), label(desc, "caption"), spacing=0)
        r.addLayout(col, 1)
        r.addWidget(control)
        return r

    def value(self):
        return {"starred": self.t_star.isChecked(), "important": self.t_imp.isChecked(),
                "older_than_days": self.days.value(),
                "senders": list(self.senders.values), "keywords": list(self.keywords.values)}

    def mark_saved(self):
        self._orig = self.value()
        self._changed()

    def _changed(self, *_):
        dirty = self.value() != self._orig
        self.dirty.setText(tr("protect.unsaved") if dirty else "")
        self.save_btn.setEnabled(dirty)


# =================================================================== history
LOG_RE = re.compile(r"^\[(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2})\] (.*)$")


def classify(text):
    t = text.lower()
    if t.startswith("خطأ") or "فشل" in t or "error" in t:
        return "error", "mdi6.alert-circle-outline", "danger"
    if t.startswith("تراجع"):
        return "undo", "mdi6.undo-variant", "accent"
    if t.startswith("فحص"):
        return "scan", "mdi6.magnify", "primary"
    if "trash" in t or "تنضيف" in t:
        return "clean", "mdi6.broom", "success"
    if t.startswith("دخول") or "خروج" in t:
        return "auth", "mdi6.account-outline", "primary"
    return "other", "mdi6.circle-small", "primary"


class HistoryPage(QWidget):
    open_folder = Signal()

    def __init__(self):
        super().__init__()
        self.entries = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        body, lay = page_body()
        outer.addWidget(body)
        tb = hbox(spacing=SP["xs"])
        self.search = SearchField(tr("history.search"))
        self.search.textChanged.connect(self.render)
        self.filter = Segmented([("all", tr("history.f_all"), None), ("clean", tr("history.f_clean"), None),
                                 ("scan", tr("history.f_scan"), None), ("undo", tr("history.f_undo"), None),
                                 ("error", tr("history.f_error"), None)])
        self.filter.changed.connect(lambda _: self.render())
        folder = button(tr("settings.open_folder"), "mdi6.folder-outline", "ghost")
        folder.clicked.connect(self.open_folder.emit)
        tb.addWidget(self.search, 1)
        tb.addWidget(self.filter)
        tb.addWidget(folder)
        lay.addLayout(tb)
        self.stack = QStackedWidget()
        self.stack.addWidget(EmptyState("mdi6.history", tr("history.empty_title"), tr("history.empty_body")))
        host = QWidget()
        self.list = QVBoxLayout(host)
        self.list.setContentsMargins(0, 0, 4, 0)
        self.list.setSpacing(SP["xs"])
        self.stack.addWidget(scroll(host))
        lay.addWidget(self.stack, 1)

    def set_log(self, text):
        self.entries = []
        for line in text.splitlines():
            m = LOG_RE.match(line.strip())
            if m:
                self.entries.append((m.group(1), m.group(2), m.group(3)))
            elif line.strip():
                self.entries.append(("", "", line.strip()))
        self.entries.reverse()
        self.render()

    def add(self, text):
        now = datetime.now()
        self.entries.insert(0, (now.strftime("%Y-%m-%d"), now.strftime("%H:%M"), text))
        self.render()

    def render(self):
        clear(self.list)
        q = self.search.text().strip().lower()
        f = self.filter.current
        shown = 0
        day = None
        card = None
        for d, t, text in self.entries[:600]:
            kind, ic, tone = classify(text)
            if (q and q not in text.lower()) or (f != "all" and kind != f):
                continue
            if d != day:
                day = d
                self.list.addWidget(label(d or "—", "caption"))
                card = Card(padding=SP["sm"], spacing=0)
                self.list.addWidget(card)
            row = QHBoxLayout()
            row.setSpacing(SP["sm"])
            row.setContentsMargins(4, 6, 4, 6)
            row.addWidget(IconBadge(ic, tone, 30, round_=True))
            msg = label(text, wrap=True)
            msg.setTextInteractionFlags(Qt.TextSelectableByMouse)
            row.addWidget(msg, 1)
            row.addWidget(label(t, "caption"))
            card.lay.addLayout(row)
            shown += 1
        self.list.addStretch()
        self.stack.setCurrentIndex(1 if shown else 0)


# =================================================================== settings + about
class SettingsPage(QWidget):
    theme_changed = Signal(str)
    language_changed = Signal(str)
    motion_changed = Signal(bool)
    account_action = Signal(str)   # signin | signout
    open_folder = Signal()
    open_url = Signal(str)

    def __init__(self, ui_settings):
        super().__init__()
        body, lay = page_body()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll(body))

        ap = SectionCard(tr("settings.appearance"), "mdi6.palette-outline")
        self.theme_sw = Segmented([("system", tr("settings.theme_system"), "mdi6.monitor"),
                                   ("light", tr("settings.theme_light"), "mdi6.white-balance-sunny"),
                                   ("dark", tr("settings.theme_dark"), "mdi6.weather-night")],
                                  ui_settings.get("theme", "system"))
        self.theme_sw.changed.connect(self.theme_changed.emit)
        self.lang_sw = Segmented([("ar", "العربية", None), ("en", "English", None)], ui_settings.get("lang", "ar"))
        self.lang_sw.changed.connect(self.language_changed.emit)
        self.motion = Toggle(bool(ui_settings.get("reduce_motion")), tr("settings.motion"))
        self.motion.toggled.connect(self.motion_changed.emit)
        ap.lay.addLayout(hbox(vbox(label(tr("settings.theme")), spacing=0), None, self.theme_sw))
        ap.lay.addWidget(hline())
        ap.lay.addLayout(hbox(vbox(label(tr("settings.language")), spacing=0), None, self.lang_sw))
        ap.lay.addWidget(hline())
        ap.lay.addLayout(hbox(vbox(label(tr("settings.motion")), label(tr("settings.motion_d"), "caption"), spacing=0),
                              None, self.motion))
        lay.addWidget(ap)

        row = hbox(spacing=SP["md"])
        acc = SectionCard(tr("settings.account"), "mdi6.account-circle-outline")
        self.acc_label = label("", "muted")
        self.acc_btn = button("", "mdi6.login")
        self.acc_btn.clicked.connect(lambda: self.account_action.emit(self._acc_action))
        acc.lay.addLayout(hbox(self.acc_label, None, self.acc_btn))
        acc.lay.addStretch()
        data = SectionCard(tr("settings.data"), "mdi6.database-lock-outline", tr("settings.data_d"))
        fb = button(tr("settings.open_folder"), "mdi6.folder-outline")
        fb.clicked.connect(self.open_folder.emit)
        data.lay.addLayout(hbox(fb, None))
        row.addWidget(acc, 1)
        row.addWidget(data, 1)
        lay.addLayout(row)

        about = SectionCard(tr("settings.about"), "mdi6.information-outline")
        top = QHBoxLayout()
        top.setSpacing(SP["md"])
        logo = QLabel()
        from PySide6.QtGui import QPixmap
        pm = QPixmap(str(asset("icon.png")))
        if not pm.isNull():
            logo.setPixmap(pm.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        top.addWidget(logo)
        names = vbox(label(f"{tr('app.name')} · {tr('app.other')}", "h2"),
                     label(f"{tr('ver', v=VERSION)}  ·  {PUBLISHER}", "muted"), spacing=2)
        top.addLayout(names, 1)
        about.lay.addLayout(top)
        about.lay.addWidget(hline())
        g = QGridLayout()
        g.setHorizontalSpacing(SP["lg"])
        g.setVerticalSpacing(SP["md"])
        feats = [("mdi6.laptop", "about.local"), ("mdi6.delete-restore", "about.trash"),
                 ("mdi6.eye-check-outline", "about.review"), ("mdi6.key-outline", "about.keys")]
        for i, (ic, k) in enumerate(feats):
            cell = hbox(IconBadge(ic, "primary", 36), vbox(label(tr(k), "h3"), label(tr(k + "_d"), "caption", wrap=True),
                                                          spacing=0), spacing=SP["sm"])
            g.addLayout(cell, i // 2, i % 2)
        about.lay.addLayout(g)
        links = hbox(spacing=SP["xs"])
        for text, ic, url in ((tr("settings.privacy"), "mdi6.shield-account-outline", PRIVACY_URL),
                              (tr("settings.website"), "mdi6.web", WEBSITE_URL),
                              (SUPPORT_EMAIL, "mdi6.email-outline", f"mailto:{SUPPORT_EMAIL}")):
            b = button(text, ic, "link", "primary")
            b.clicked.connect(lambda _=False, u=url: self.open_url.emit(u))
            links.addWidget(b)
        links.addStretch()
        about.lay.addLayout(links)
        lay.addWidget(about)
        lay.addStretch()

    def set_account(self, signed_in, text):
        self.acc_label.setText(text)
        self._acc_action = "signout" if signed_in else "signin"
        self.acc_btn.setText(tr("acct.sign_out") if signed_in else tr("acct.sign_in"))
        self.acc_btn.setIcon(icon("mdi6.logout" if signed_in else "mdi6.login", "text"))
