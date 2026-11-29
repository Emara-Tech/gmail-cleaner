"""منظّف الإيميل — Inbox Sweep (Windows desktop app)."""
import json
import shutil
import sys
from datetime import datetime

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFileDialog, QFrame, QHBoxLayout,
                               QLabel, QMainWindow, QProgressBar, QPushButton, QVBoxLayout,
                               QWidget)

from common import Worker, open_file
from gmail_service import GmailClient, MissingCredentials, friendly_error
from imap_service import ImapClient
from report import write_report
from rules import (Settings, app_dir, append_log, last_run_path, log_path, new_rule,
                   rule_title)
from ui import i18n
from ui.components import (Avatar, ConfirmDialog, FadeStack, ToastHost, button, hbox, label,
                           notice, play_success, vbox)
from ui.dialogs import AccountDialog, ReviewDialog, RuleDialog
from ui.i18n import tr
from ui.pages import (CleanPage, DashboardPage, HistoryPage, ProtectPage, SendersPage,
                      SettingsPage)
from ui.style import asset, icon, theme
from ui.tokens import SP
from version import APP_NAME_EN, VERSION


def make_client(account):
    if account.get("type") == "imap" and account.get("host") and account.get("email"):
        return ImapClient(account)
    return GmailClient()


NAV = [  # key, title key, subtitle key, icon
    ("dash", "nav.dashboard", "dash.subtitle", "mdi6.view-dashboard-outline"),
    ("clean", "nav.clean", "clean.subtitle", "mdi6.broom"),
    ("senders", "nav.senders", "senders.subtitle", "mdi6.account-multiple-outline"),
    ("protect", "nav.protect", "protect.subtitle", "mdi6.shield-check-outline"),
    ("history", "nav.history", "history.subtitle", "mdi6.history"),
    ("settings", "nav.settings", "settings.subtitle", "mdi6.cog-outline"),
]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = Settings()
        self.client = make_client(self.settings.account)
        self.worker = None
        self.dash_data = None
        self.current_page = 0
        self.reset_scan()
        self.setWindowTitle(f"{tr('app.name')} — {APP_NAME_EN}")
        self.resize(1320, 840)
        self.setMinimumSize(1060, 680)
        self.toasts = ToastHost(self)
        self.build_ui()
        if self.client.has_saved_login():
            self.do_login(interactive=False)

    # ================================================================ layout
    def build_ui(self):
        old = self.centralWidget()
        root = QWidget()
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addWidget(self._sidebar())
        right = QWidget()
        right.setObjectName("page")
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)
        rv.addWidget(self._header())
        self.stack = FadeStack()
        ui = self.settings.ui
        self.dash = DashboardPage()
        self.clean = CleanPage(ui.get("clean_view", "cards"))
        self.senders = SendersPage()
        self.protect = ProtectPage(self.settings.protect)
        self.history = HistoryPage()
        self.settings_page = SettingsPage(ui)
        for w in (self.dash, self.clean, self.senders, self.protect, self.history, self.settings_page):
            self.stack.addWidget(w)
        rv.addWidget(self.stack, 1)
        rv.addWidget(self._statusbar())
        h.addWidget(right, 1)
        self.setCentralWidget(root)
        if old is not None:
            old.deleteLater()
        self._wire()
        self.action_buttons = ([self.dash.refresh_btn] + self.clean.action_buttons()
                               + self.senders.action_buttons())
        # initial data
        if log_path().exists():
            self.history.set_log(log_path().read_text(encoding="utf-8"))
        self.refresh_rules()
        self.update_account()
        if self.dash_data:
            self.dash.show_stats(*self.dash_data)
        else:
            self.dash.show_empty()
        self.go(self.current_page, animate=False)

    def _sidebar(self):
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(236)
        v = QVBoxLayout(side)
        v.setContentsMargins(SP["sm"], SP["lg"], SP["sm"], SP["md"])
        v.setSpacing(2)
        logo = QLabel()
        pm = QPixmap(str(asset("icon.png")))
        if not pm.isNull():
            logo.setPixmap(pm.scaled(36, 36, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        b1 = QLabel(tr("app.name"))
        b1.setObjectName("brand")
        b2 = QLabel(tr("app.other"))
        b2.setObjectName("brandSub")
        v.addLayout(hbox(logo, vbox(b1, b2, spacing=0), None, spacing=SP["sm"], margins=(SP["xs"], 0, 0, SP["lg"])))
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_btns = []
        for i, (key, t, _, ic) in enumerate(NAV):
            b = QPushButton("  " + tr(t))
            b.setObjectName("navBtn")
            b.setCheckable(True)
            b.setIcon(icon(ic, "sidebar_text"))
            b.setIconSize(QSize(18, 18))
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(40)
            b.clicked.connect(lambda _=False, i=i: self.go(i))
            self.nav_group.addButton(b, i)
            self.nav_btns.append(b)
            v.addWidget(b)
        v.addStretch()
        foot = QLabel(tr("ver", v=VERSION))
        foot.setObjectName("sideFoot")
        foot.setContentsMargins(SP["sm"], 0, 0, 0)
        v.addWidget(foot)
        return side

    def _header(self):
        hdr = QFrame()
        hdr.setObjectName("header")
        h = QHBoxLayout(hdr)
        h.setContentsMargins(SP["lg"], SP["lg"], SP["lg"], SP["sm"])
        self.page_title = QLabel()
        self.page_title.setObjectName("pageTitle")
        self.page_sub = QLabel()
        self.page_sub.setObjectName("pageSub")
        h.addLayout(vbox(self.page_title, self.page_sub, spacing=2), 1)
        self.chip = QFrame()
        self.chip.setObjectName("accountChip")
        cl = QHBoxLayout(self.chip)
        cl.setContentsMargins(6, 3, 12, 3)
        cl.setSpacing(SP["xs"])
        self.chip_avatar = Avatar("?", 24)
        self.chip_text = label("")
        cl.addWidget(self.chip_avatar)
        cl.addWidget(self.chip_text)
        h.addWidget(self.chip, 0, Qt.AlignVCenter)
        self.login_btn = button("", None)
        self.login_btn.clicked.connect(self.toggle_login)
        h.addWidget(self.login_btn, 0, Qt.AlignVCenter)
        return hdr

    def _statusbar(self):
        bar = QFrame()
        bar.setObjectName("actionBar")
        bar.setFixedHeight(40)
        h = QHBoxLayout(bar)
        h.setContentsMargins(SP["lg"], 0, SP["lg"], 0)
        self.status_lbl = label(tr("st.ready"), "caption")
        self.progress = QProgressBar()
        self.progress.setFixedWidth(260)
        self.progress.setTextVisible(False)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        self.progress_txt = label("", "caption")
        self.cancel_btn = button(tr("st.stop"), "mdi6.stop-circle-outline", "ghost")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self.cancel_work)
        h.addWidget(self.status_lbl, 1)
        h.addWidget(self.progress_txt)
        h.addWidget(self.progress)
        h.addWidget(self.cancel_btn)
        return bar

    def _wire(self):
        d, c, s, p, hi, st = self.dash, self.clean, self.senders, self.protect, self.history, self.settings_page
        d.refresh.connect(self.refresh_dashboard)
        d.clean.connect(lambda name, q: self.require_login() and self.run_clean([(name, q, "q:" + q)]))
        c.scan.connect(self.scan_rules_now)
        c.review.connect(self.clean_rules)
        c.undo.connect(self.undo_last)
        c.add_rule.connect(self.add_rule)
        c.rule_action.connect(self.on_rule_action)
        c.rule_toggled.connect(self.on_rule_toggled)
        c.preview.connect(self.preview_rule)
        c.view_changed.connect(self.on_view_changed)
        s.analyse.connect(self.scan_senders)
        s.make_rule.connect(self.senders_to_rule)
        s.protect.connect(self.senders_to_protect)
        s.clean.connect(lambda lst: self.require_login() and self.run_clean([(a, f"from:{a}", "q:from:" + a) for a in lst]))
        p.save.connect(self.save_protect)
        hi.open_folder.connect(lambda: open_file(app_dir()))
        st.theme_changed.connect(self.set_theme)
        st.language_changed.connect(self.set_language)
        st.motion_changed.connect(self.set_motion)
        st.account_action.connect(lambda a: self.toggle_login())
        st.open_folder.connect(lambda: open_file(app_dir()))
        st.open_url.connect(lambda u: QDesktopServices.openUrl(QUrl(u)))

    def go(self, i, animate=True):
        self.current_page = i
        self.nav_btns[i].setChecked(True)
        for j, b in enumerate(self.nav_btns):
            b.setIcon(icon(NAV[j][3], "#FFFFFF" if j == i else "sidebar_muted"))
        self.page_title.setText(tr(NAV[i][1]))
        self.page_sub.setText(tr(NAV[i][2]))
        if animate:
            self.stack.set_index(i)
        else:
            self.stack.setCurrentIndex(i)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.toasts._layout()

    # ================================================================ appearance
    def _save_ui(self, **kw):
        self.settings.ui.update(kw)
        self.settings.save()

    def set_theme(self, mode):
        self._save_ui(theme=mode)
        theme.set_mode(mode)
        self.build_ui()

    def set_language(self, lang):
        self._save_ui(lang=lang)
        theme.set_language(lang)
        self.setWindowTitle(f"{tr('app.name')} — {APP_NAME_EN}")
        self.build_ui()

    def set_motion(self, on):
        self._save_ui(reduce_motion=bool(on))
        theme.set_reduce_motion(on)

    def on_view_changed(self, view):
        self._save_ui(clean_view=view)

    # ================================================================ helpers
    def toast(self, text, kind="success"):
        self.toasts.show(text, kind)

    def log(self, line):
        append_log(line)
        self.history.add(line)

    def require_login(self):
        if not self.client.service:
            self.toast(tr("toast.login_first"), "info")
            return False
        return True

    def update_account(self):
        signed = bool(self.client.service)
        if signed:
            kind_name = "Gmail" if self.client.kind == "gmail" else self.settings.account.get("provider", "IMAP")
            if kind_name == "إيميل شركة / سيرفر تاني":
                kind_name = "IMAP"
            self.chip_avatar.set_text(self.client.email or "?")
            self.chip_text.setText(f"{self.client.email}  ·  {kind_name}")
            self.chip.setVisible(True)
            self.login_btn.setText(tr("acct.sign_out"))
            self.login_btn.setIcon(icon("mdi6.logout", "text"))
            self.login_btn.setProperty("variant", "ghost")
            self.settings_page.set_account(True, f"{self.client.email} · {kind_name}")
        else:
            self.chip.setVisible(False)
            self.login_btn.setText(tr("acct.sign_in"))
            self.login_btn.setIcon(icon("mdi6.login", "primary_text"))
            self.login_btn.setProperty("variant", "primary")
            self.settings_page.set_account(False, tr("acct.signed_out"))
        self.login_btn.style().unpolish(self.login_btn)
        self.login_btn.style().polish(self.login_btn)
        self.refresh_rules()

    # ================================================================ scan cache
    def reset_scan(self):
        """Results of the last scan; reused until the user scans again or the rules/protection change."""
        self.scan = {"key": None, "ids": {}, "headers": {}, "time": None}

    def scan_key(self, protect):
        return (self.client.email, json.dumps(protect, sort_keys=True, ensure_ascii=False))

    def ensure_scan_key(self, protect):
        k = self.scan_key(protect)
        if self.scan["key"] != k:
            self.reset_scan()
            self.scan["key"] = k

    def drop_from_scan(self, ids):
        gone = set(ids)
        for k in list(self.scan["ids"]):
            self.scan["ids"][k] = [i for i in self.scan["ids"][k] if i not in gone]
        for i in gone:
            self.scan["headers"].pop(i, None)

    def active_rules(self):
        return [r for r in self.settings.rules if r.get("enabled") and self.client.supports(r["query"])]

    def refresh_rules(self):
        rows = []
        for r in self.settings.rules:
            ids = self.scan["ids"].get(r["id"])
            rows.append({"id": r["id"], "title": rule_title(r, tr), "query": r["query"],
                         "enabled": bool(r.get("enabled")), "supported": self.client.supports(r["query"]),
                         "count": None if ids is None else len(ids)})
        self.clean.set_rules(rows)
        active = self.active_rules()
        scanned = [r for r in active if r["id"] in self.scan["ids"]]
        unique = None
        if scanned:
            unique = len({i for r in scanned for i in self.scan["ids"][r["id"]]})   # no double counting
        stale = len(scanned) < len(active)
        self.clean.set_summary(len(active), len(self.settings.rules), unique, self.scan["time"], stale)
        self.clean.set_enabled_actions(last_run_path().exists(), bool(active))

    # ================================================================ worker plumbing
    def start(self, fn, *args, on_done=None, busy_text=""):
        if self.worker and self.worker.isRunning():
            self.worker.wait(5000)   # a worker that just emitted its result
        self.worker = Worker(fn, *args)
        self.worker.progress.connect(self.on_progress)
        self.worker.done.connect(lambda res: self.finish(res, on_done))
        self.worker.failed.connect(self.on_failed)
        for b in self.action_buttons + [self.login_btn]:
            b.setEnabled(False)
        self.cancel_btn.setVisible(True)
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        self.status_lbl.setText(busy_text)
        self.worker.start()

    def busy(self):
        return bool(self.worker and self.worker.isRunning())

    def on_progress(self, cur, total, msg):
        if total > 0:
            self.progress.setRange(0, total)
            self.progress.setValue(cur)
            self.progress_txt.setText(f"{cur:,} / {total:,}")
        else:
            self.progress.setRange(0, 0)
            self.progress_txt.setText("")
        if msg:
            self.status_lbl.setText(i18n.tr_label(msg))

    def idle(self):
        for b in self.action_buttons + [self.login_btn]:
            b.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self.progress.setVisible(False)
        self.progress_txt.setText("")
        self.refresh_rules()

    def finish(self, res, on_done):
        self.status_lbl.setText(tr("st.ready"))
        self.idle()
        if on_done:
            on_done(res)

    def on_failed(self, e):
        self.idle()
        if isinstance(e, MissingCredentials):
            self.ask_for_credentials()
            return
        msg = friendly_error(e)
        self.status_lbl.setText(tr("st.error"))
        self.log(f"خطأ: {msg}")
        if self.dash.stack.currentIndex() == 1:
            if self.dash_data:
                self.dash.show_stats(*self.dash_data)
            else:
                self.dash.show_empty()
        self.toast(msg, "error")

    def cancel_work(self):
        if self.worker:
            self.worker.cancel()
            self.status_lbl.setText(tr("st.stopping"))

    # ================================================================ login
    def toggle_login(self):
        if self.busy():
            return
        if self.client.service:
            self.client.sign_out()
            self.reset_scan()
            self.dash_data = None
            self.dash.show_empty()
            self.update_account()
            self.log("تسجيل خروج")
            self.toast(tr("toast.signed_out"), "info")
            return
        d = AccountDialog(self, self.settings.account)
        if not d.exec():
            return
        acc, password, remember = d.result_account()
        self.settings.account = acc
        self.settings.save()
        self.client = make_client(acc)
        self.reset_scan()
        self.do_login(interactive=True, password=password, remember=remember)

    def do_login(self, interactive, password=None, remember=True):
        def job(w):
            if self.client.kind == "imap":
                return self.client.sign_in(interactive=interactive, password=password, remember=remember)
            return self.client.sign_in(interactive=interactive)

        def done(email):
            self.status_lbl.setText(tr("st.signed_in"))
            self.update_account()
            self.log(f"دخول: {email}")
            if interactive:
                self.toast(tr("toast.signed_in", email=email))
            self.load_cached_dashboard()

        self.start(job, on_done=done,
                   busy_text=tr("st.signing_in_browser") if interactive and self.client.kind == "gmail"
                   else tr("st.signing_in"))

    def ask_for_credentials(self):
        if not ConfirmDialog.ask(self, tr("cred.title"), tr("cred.body"), tr("acct.continue"),
                                 icon_name="mdi6.file-key-outline"):
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("cred.title"), "", "JSON (*.json)")
        if not path:
            return
        try:
            data = json.loads(open(path, encoding="utf-8").read())
            if "installed" not in data:
                raise ValueError
        except Exception:
            self.toast(tr("cred.bad"), "error")
            return
        shutil.copy(path, app_dir() / "credentials.json")
        self.do_login(interactive=True)

    # ================================================================ dashboard
    def dash_cache_path(self):
        return app_dir() / "dashboard.json"

    def load_cached_dashboard(self):
        try:
            d = json.loads(self.dash_cache_path().read_text(encoding="utf-8"))
            if d.get("email") == self.client.email:
                self.dash_data = (d["stats"], [tuple(x) for x in d["senders"]], datetime.fromisoformat(d["time"]))
                self.dash.show_stats(*self.dash_data)
                return
        except Exception:
            pass
        self.dash.show_empty()

    def refresh_dashboard(self):
        if not self.require_login() or self.busy():
            return

        def job(w):
            st = self.client.stats(report=lambda m: w.report(0, 0, m))
            senders = self.client.top_senders(
                500, is_cancelled=w.cancelled,
                on_progress=lambda c, t: w.report(c, t, tr("st.senders_scan")))
            return st, senders

        def done(res):
            st, senders = res
            now = datetime.now()
            self.dash_data = (st, senders, now)
            self.dash.show_stats(*self.dash_data)
            try:
                self.dash_cache_path().write_text(json.dumps(
                    {"email": self.client.email, "time": now.isoformat(), "stats": st, "senders": senders},
                    ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
            self.status_lbl.setText(tr("st.dashboard_updated"))

        self.dash.show_loading()
        self.start(job, on_done=done, busy_text=tr("st.loading_dashboard"))

    # ================================================================ rules
    def on_rule_toggled(self, rid, on):
        for r in self.settings.rules:
            if r["id"] == rid:
                r["enabled"] = bool(on)
        self.settings.save()
        self.refresh_rules()

    def on_rule_action(self, rid, action):
        if action == "preview":
            self.preview_rule(rid)
        elif action == "edit":
            self.edit_rule(rid)
        elif action == "delete":
            self.delete_rule(rid)

    def add_rule(self):
        d = RuleDialog(self)
        if d.exec():
            self.settings.rules.append(new_rule(d.name.text().strip(), d.query.text().strip()))
            self.settings.save()
            self.refresh_rules()
            self.toast(tr("toast.rule_added"))

    def edit_rule(self, rid):
        rule = next((r for r in self.settings.rules if r["id"] == rid), None)
        if not rule:
            return
        d = RuleDialog(self, rule_title(rule, tr), rule["query"])
        if d.exec():
            if d.name.text().strip() != rule_title(rule, tr):
                rule["name"] = d.name.text().strip()
            if d.query.text().strip() != rule["query"]:
                rule["query"] = d.query.text().strip()
                self.scan["ids"].pop(rid, None)          # stale: the rule changed
            self.settings.save()
            self.refresh_rules()
            self.toast(tr("toast.saved"))

    def delete_rule(self, rid):
        rule = next((r for r in self.settings.rules if r["id"] == rid), None)
        if not rule:
            return
        name = rule_title(rule, tr)
        if ConfirmDialog.ask(self, tr("clean.delete_title"), tr("clean.delete_body", name=name), tr("delete"),
                             danger=True, icon_name="mdi6.delete-outline"):
            self.scan["ids"].pop(rid, None)
            self.settings.rules.remove(rule)
            self.settings.save()
            self.refresh_rules()
            self.toast(tr("toast.rule_deleted"), "info")

    def preview_rule(self, rid):
        rule = next((r for r in self.settings.rules if r["id"] == rid), None)
        if not rule:
            return
        title = rule_title(rule, tr)
        if not self.client.supports(rule["query"]):
            self.clean.set_preview(tr("clean.unsupported_tip"), [])
            return
        if not self.client.service or self.busy():
            return
        protect = self.settings.protect
        self.clean.set_preview_loading(rule["query"])
        self.start(lambda w: self.client.sample(rule["query"], protect, 20),
                   on_done=lambda rows: self.clean.set_preview(rule["query"], rows), busy_text=tr("st.sample"))

    # ================================================================ scan / clean
    def scan_rules_now(self):
        """Explicit (re)scan — the only place a fresh check happens for rules."""
        if not self.require_login() or self.busy():
            return
        rules = self.active_rules()
        if not rules:
            self.toast(tr("toast.select_rule"), "info")
            return
        protect = self.settings.protect
        self.reset_scan()
        self.ensure_scan_key(protect)

        def job(w):
            res = {}
            for rule in rules:
                if w.cancelled():
                    break
                name = rule_title(rule, tr)
                res[rule["id"]] = self.client.find(
                    rule["query"], protect, is_cancelled=w.cancelled,
                    on_progress=lambda n, name=name: w.report(0, 0, tr("st.scanning", name=name, n=n)))
            return res

        def done(res):
            self.scan["ids"].update(res)
            self.scan["time"] = datetime.now()
            total = len({i for ids in res.values() for i in ids})
            self.refresh_rules()
            self.status_lbl.setText(tr("st.scan_done", n=total))
            self.log(f"فحص: {total:,} رسالة")

        self.start(job, on_done=done, busy_text=tr("clean.scan"))

    def clean_rules(self, report_only=False):
        if not self.require_login() or self.busy():
            return
        rules = self.active_rules()
        if not rules:
            self.toast(tr("toast.select_rule"), "info")
            return
        self.run_clean([(rule_title(r, tr), r["query"], r["id"]) for r in rules], report_only=report_only)

    def run_clean(self, named_queries, report_only=False):
        """named_queries: (name, rule_query, cache_key). Uses the saved scan when it exists; scans only what
        was never scanned. Emails matched by several rules are counted once. Trash only after review."""
        if self.busy():
            return
        protect = self.settings.protect
        self.ensure_scan_key(protect)

        def collect(w):
            all_ids, rule_of, seen = [], {}, set()
            for name, q, key in named_queries:
                if w.cancelled():
                    return None
                ids = self.scan["ids"].get(key)
                if ids is None:
                    ids = self.client.find(
                        q, protect, is_cancelled=w.cancelled,
                        on_progress=lambda n, name=name: w.report(0, 0, tr("st.scanning", name=name, n=n)))
                    if w.cancelled():
                        return None
                    self.scan["ids"][key] = ids
                for i in ids:
                    if i not in seen:
                        seen.add(i)
                        all_ids.append(i)
                        rule_of[i] = name
            need = [i for i in all_ids if i not in self.scan["headers"]]
            if need:
                hdrs = self.client.headers(need, is_cancelled=w.cancelled,
                                           on_progress=lambda c, t: w.report(c, t, tr("st.preparing")))
                if w.cancelled():
                    return None
                self.scan["headers"].update(hdrs)
            return [(i, rule_of[i], self.scan["headers"].get(i, {})) for i in all_ids]

        def export(items, prot):
            per = {}
            for rule, _ in items:
                per[rule] = per.get(rule, 0) + 1
            open_file(write_report(self.client.email, items, per, prot))

        def confirm(items):
            if self.scan["time"] is None:
                self.scan["time"] = datetime.now()
            self.refresh_rules()
            if items is None:
                self.status_lbl.setText(tr("st.cancelled"))
                return
            if not items:
                self.status_lbl.setText(tr("toast.nothing"))
                self.toast(tr("toast.nothing"), "info")
                return
            d = ReviewDialog(self, items, protect, report_only=report_only, export=export)
            if not d.exec() or report_only:
                self.status_lbl.setText(tr("st.nothing_moved"))
                return
            ids = d.selected_ids()
            if not ids:
                self.status_lbl.setText(tr("st.nothing_moved"))
                return
            chosen = set(ids)
            per = {}
            for i, rule, _ in items:
                if i in chosen:
                    per[rule] = per.get(rule, 0) + 1
            self.start(trash_job, ids, per, on_done=trashed, busy_text=tr("st.trashing"))

        def trash_job(w, ids, per):
            result, undo = self.client.trash(ids, is_cancelled=w.cancelled,
                                             on_progress=lambda c, t: w.report(c, t, tr("st.trashing")))
            if result["ok"]:
                last_run_path().write_text(json.dumps(undo), encoding="utf-8")
            return result, per

        def trashed(res):
            result, per = res
            ok, gone, failed = result["ok"], result["gone"], result["failed"]
            self.drop_from_scan(ok + gone)
            self.refresh_rules()
            summary = "، ".join(f"{n}: {c:,}" for n, c in per.items() if c)
            self.log(f"اتنقل {len(ok):,} رسالة للـ Trash ({summary})"
                     + (f" — {len(gone):,} كانت اتمسحت قبل كده" if gone else "")
                     + (f" — {len(failed):,} ما اتنقلتش" if failed else ""))
            msg = tr("toast.cleaned", n=len(ok))
            if gone:
                msg += " · " + tr("toast.cleaned_gone", n=len(gone))
            self.status_lbl.setText(msg)
            self.toast(msg, "success")
            if ok:
                play_success(self)
            if failed:
                self.toast(tr("toast.failed_some", n=len(failed)), "warning")

        self.start(collect, on_done=confirm, busy_text=tr("st.preparing"))

    def undo_last(self):
        if not self.require_login() or self.busy():
            return
        p = last_run_path()
        if not p.exists():
            notice(self, tr("undo.title"), tr("undo.none"))
            return
        undo = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(undo, list):  # file from the first version (Gmail ids)
            undo = {"kind": "gmail", "ids": undo, "count": len(undo)}
        if undo.get("kind") != self.client.kind or (undo.get("email") and undo["email"] != self.client.email):
            notice(self, tr("undo.title"), tr("undo.other", e=undo.get("email", "Gmail")))
            return
        total = undo.get("count", 0)
        if not ConfirmDialog.ask(self, tr("undo.title"), tr("undo.confirm", n=total), tr("undo.do"),
                                 icon_name="mdi6.undo-variant"):
            return

        def job(w):
            return self.client.untrash(undo, is_cancelled=w.cancelled,
                                       on_progress=lambda c, t: w.report(c, t, tr("st.restoring")))

        def done(n):
            p.unlink(missing_ok=True)
            self.reset_scan()
            self.refresh_rules()
            self.log(f"تراجع: رجع {n:,} رسالة")
            self.status_lbl.setText(tr("toast.restored", n=n))
            self.toast(tr("toast.restored", n=n))

        self.start(job, on_done=done, busy_text=tr("st.restoring"))

    # ================================================================ senders
    def scan_senders(self, n):
        if not self.require_login() or self.busy():
            return
        self.start(lambda w: self.client.top_senders(
            n, is_cancelled=w.cancelled, on_progress=lambda c, t: w.report(c, t, tr("st.senders_scan"))),
            on_done=lambda rows: self.senders.set_rows(rows), busy_text=tr("st.senders_scan"))

    def senders_to_rule(self, lst):
        if not lst:
            self.toast(tr("toast.select_senders"), "info")
            return
        q = "from:(" + " OR ".join(lst) + ")"
        name = lst[0] if len(lst) == 1 else tr("senders.rule_name", n=len(lst))
        self.settings.rules.append(new_rule(name, q))
        self.settings.save()
        self.refresh_rules()
        self.go(1)
        self.toast(tr("toast.rule_added"))

    def senders_to_protect(self, lst):
        if not lst:
            self.toast(tr("toast.select_senders"), "info")
            return
        p = dict(self.settings.protect)
        p["senders"] = list(dict.fromkeys(list(p.get("senders", [])) + lst))
        self.save_protect(p, quiet=True)
        self.protect.senders.set_values(p["senders"])
        self.protect.mark_saved()
        self.toast(tr("toast.protected_added", n=len(lst)))

    # ================================================================ protection
    def save_protect(self, value, quiet=False):
        changed = value != self.settings.protect
        self.settings.protect = value
        self.settings.save()
        self.protect.mark_saved()
        if changed:
            self.reset_scan()       # stale: results depended on the old protection
            self.refresh_rules()
        if not quiet:
            self.toast(tr("toast.scan_reset") if changed and self.client.service else tr("toast.saved"),
                       "info" if changed else "success")


# ---------------------------------------------------------------- auto mode
def run_auto():
    """InboxSweep.exe --auto : clean enabled rules without UI (for Task Scheduler)."""
    settings = Settings()
    client = make_client(settings.account)
    try:
        client.sign_in(interactive=False)
        all_ids, seen, per, rule_of = [], set(), {}, {}
        for rule in [r for r in settings.rules if r.get("enabled") and client.supports(r["query"])]:
            ids = client.find(rule["query"], settings.protect)
            new = [i for i in ids if i not in seen]
            seen.update(new)
            all_ids.extend(new)
            per[rule["name"]] = len(new)
            for i in new:
                rule_of[i] = rule["name"]
        report, moved = "", 0
        if all_ids:
            hdrs = client.headers(all_ids)
            report = write_report(client.email, [(rule_of[i], hdrs.get(i, {})) for i in all_ids],
                                  per, settings.protect)
            result, undo = client.trash(all_ids)
            moved = len(result["ok"])
            if moved:
                last_run_path().write_text(json.dumps(undo), encoding="utf-8")
        summary = "، ".join(f"{n}: {c}" for n, c in per.items() if c)
        append_log(f"تنضيف تلقائي: {moved} رسالة ({summary}) {report}")
        return 0
    except Exception as e:  # noqa: BLE001
        append_log(f"تنضيف تلقائي فشل: {friendly_error(e)}")
        return 1


def make_app(argv):
    app = QApplication(argv)
    app.setApplicationName(APP_NAME_EN)
    app.setWindowIcon(QIcon(str(asset("icon.png"))))
    ui = Settings().ui
    theme.install(app, ui.get("theme", "system"), ui.get("lang", "ar"), bool(ui.get("reduce_motion")))
    return app


def self_test():
    """InboxSweep.exe --selftest : build every screen in both themes and languages, offscreen (CI)."""
    import os
    import traceback
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    out = app_dir() / "selftest.txt"
    try:
        app = make_app(sys.argv)
        win = MainWindow()
        for mode in ("light", "dark"):
            for lang in ("ar", "en"):
                theme.set_mode(mode)
                theme.set_language(lang)
                win.build_ui()
                for i in range(len(NAV)):
                    win.go(i, animate=False)
                    app.processEvents()
        AccountDialog(win)
        RuleDialog(win, "x", "from:a")
        ReviewDialog(win, [("1", "r", {"From": "A <a@b.c>", "Subject": "s",
                                       "Date": "Mon, 1 Jan 2024 10:00:00 +0000"})], {})
        assert not icon("mdi6.broom").isNull(), "icons missing"
        assert asset("icon.png").exists() and asset("fonts").exists(), "assets missing"
        from PySide6.QtGui import QFontDatabase
        fams = QFontDatabase.families()
        assert "Inter" in fams and "IBM Plex Sans Arabic" in fams, "fonts missing"
        import gmail_service
        bundled = any(p.exists() for p in gmail_service.credentials_candidates()[:1])
        out.write_text(f"OK bundled_google_client={bundled}", encoding="utf-8")
        return 0
    except Exception:
        out.write_text("FAIL\n" + traceback.format_exc(), encoding="utf-8")
        return 1


def main():
    if "--selftest" in sys.argv:
        sys.exit(self_test())
    if "--auto" in sys.argv:
        sys.exit(run_auto())
    if sys.platform == "win32":
        try:  # own taskbar icon instead of python's
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EmaraTech.InboxSweep")
        except Exception:
            pass
    app = make_app(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
