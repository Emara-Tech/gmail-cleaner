"""منظّف الإيميل — Inbox Sweep (Windows desktop app)."""
import json
import shutil
import sys
from datetime import datetime

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QFileDialog, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
    QPlainTextEdit, QProgressBar, QPushButton, QSpinBox, QStackedWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from common import Worker, num, open_file
from dashboard import Dashboard
from dialogs import AccountDialog, ReviewDialog, RuleDialog, SampleDialog
from gmail_service import GmailClient, MissingCredentials, friendly_error
from imap_service import ImapClient
from report import write_report
from rules import (Settings, app_dir, append_log, last_run_path, log_path,
                   new_rule)
from theme import ACCENT, ACCENT_SOFT, asset, icon, kind, stylesheet
from version import (APP_NAME_AR, APP_NAME_EN, PRIVACY_URL, PUBLISHER,
                     SUPPORT_EMAIL, VERSION)


def make_client(account):
    if account.get("type") == "imap" and account.get("host") and account.get("email"):
        return ImapClient(account)
    return GmailClient()


def card(title=None, hint=None):
    """A white rounded card with an optional title; returns (frame, layout)."""
    f = QFrame()
    f.setObjectName("card")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(18, 14, 18, 14)
    lay.setSpacing(10)
    if title:
        t = QLabel(title)
        t.setObjectName("cardTitle")
        lay.addWidget(t)
    if hint:
        h = QLabel(hint)
        h.setObjectName("hint")
        h.setWordWrap(True)
        lay.addWidget(h)
    return f, lay


def page():
    w = QWidget()
    w.setObjectName("page")
    lay = QVBoxLayout(w)
    lay.setContentsMargins(24, 20, 24, 20)
    lay.setSpacing(16)
    return w, lay


def table(headers):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setAlternatingRowColors(True)
    t.verticalHeader().setVisible(False)
    t.setShowGrid(False)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.verticalHeader().setDefaultSectionSize(38)
    t.setFocusPolicy(Qt.NoFocus)
    return t


NAV = [  # (key, title, icon)
    ("dash", "لوحة الإيميل", "mdi6.view-dashboard-outline"),
    ("clean", "التنضيف", "mdi6.broom"),
    ("senders", "المرسلين", "mdi6.account-multiple-outline"),
    ("protect", "الحماية", "mdi6.shield-check-outline"),
    ("log", "السجل", "mdi6.history"),
    ("about", "عن البرنامج", "mdi6.information-outline"),
]


# ---------------------------------------------------------------- main window
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME_AR} — {APP_NAME_EN}")
        self.resize(1240, 800)
        self.setMinimumSize(1000, 660)
        self.settings = Settings()
        self.client = make_client(self.settings.account)
        self.worker = None
        self.action_buttons = []
        self.reset_scan()

        root = QWidget()
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addWidget(self._build_sidebar())

        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)
        rv.addWidget(self._build_header())
        self.stack = QStackedWidget()
        self.pages = {
            "dash": self._build_dash_page(),
            "clean": self._build_clean_page(),
            "senders": self._build_senders_page(),
            "protect": self._build_protect_page(),
            "log": self._build_log_page(),
            "about": self._build_about_page(),
        }
        for key, _, _ in NAV:
            self.stack.addWidget(self.pages[key])
        rv.addWidget(self.stack, 1)
        rv.addWidget(self._build_statusbar())
        h.addWidget(right, 1)
        self.setCentralWidget(root)

        self.nav.setCurrentRow(0)
        self.refresh_rules_table()
        self.set_signed_in(False)
        if self.client.has_saved_login():
            self.do_login(interactive=False)

    # ================================================================ layout
    def _build_sidebar(self):
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(230)
        v = QVBoxLayout(side)
        v.setContentsMargins(0, 18, 0, 14)
        v.setSpacing(4)
        top = QHBoxLayout()
        top.setContentsMargins(18, 0, 18, 10)
        logo = QLabel()
        pm = QPixmap(str(asset("icon.png")))
        if not pm.isNull():
            logo.setPixmap(pm.scaled(38, 38, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        names = QVBoxLayout()
        names.setSpacing(0)
        b1 = QLabel(APP_NAME_AR)
        b1.setObjectName("brand")
        b2 = QLabel(APP_NAME_EN)
        b2.setObjectName("brandSub")
        names.addWidget(b1)
        names.addWidget(b2)
        top.addWidget(logo)
        top.addLayout(names)
        top.addStretch()
        v.addLayout(top)

        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setIconSize(QSize(20, 20))
        self.nav.setFocusPolicy(Qt.NoFocus)
        for key, title, ic in NAV:
            it = QListWidgetItem(icon(ic, "#CBD5E1"), "  " + title)
            it.setData(Qt.UserRole, key)
            it.setSizeHint(QSize(200, 44))
            self.nav.addItem(it)
        self.nav.currentRowChanged.connect(self.on_nav)
        v.addWidget(self.nav, 1)
        ver = QLabel(f"  الإصدار {VERSION}")
        ver.setObjectName("ver")
        ver.setContentsMargins(18, 0, 18, 0)
        v.addWidget(ver)
        return side

    def _build_header(self):
        hdr = QFrame()
        hdr.setObjectName("header")
        hdr.setFixedHeight(64)
        h = QHBoxLayout(hdr)
        h.setContentsMargins(24, 0, 24, 0)
        self.page_title = QLabel()
        self.page_title.setObjectName("pageTitle")
        self.page_title.setMinimumWidth(260)
        h.addWidget(self.page_title)
        h.addStretch()
        self.account_chip = QLabel()
        self.account_chip.setFixedHeight(30)
        h.addWidget(self.account_chip, 0, Qt.AlignVCenter)
        self.login_btn = QPushButton()
        self.login_btn.clicked.connect(self.toggle_login)
        h.addWidget(self.login_btn)
        return hdr

    def _build_statusbar(self):
        bar = QFrame()
        bar.setObjectName("statusbar")
        bar.setFixedHeight(46)
        h = QHBoxLayout(bar)
        h.setContentsMargins(24, 0, 24, 0)
        self.status_lbl = QLabel("جاهز")
        self.status_lbl.setObjectName("muted")
        self.progress = QProgressBar()
        self.progress.setFixedWidth(320)
        self.progress.setValue(0)
        self.progress.setFormat("")
        self.cancel_btn = QPushButton("إيقاف")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_work)
        h.addWidget(self.status_lbl, 1)
        h.addWidget(self.progress)
        h.addWidget(self.cancel_btn)
        return bar

    def on_nav(self, row):
        if row < 0:
            return
        self.stack.setCurrentIndex(row)
        self.page_title.setText(NAV[row][1])
        for i in range(self.nav.count()):
            it = self.nav.item(i)
            it.setIcon(icon(NAV[i][2], "white" if i == row else "#CBD5E1"))

    def go(self, key):
        self.nav.setCurrentRow([k for k, _, _ in NAV].index(key))

    # ---------------------------------------------------------- dashboard
    def _build_dash_page(self):
        w, lay = page()
        self.dashboard = Dashboard()
        self.dashboard.refresh_requested.connect(self.refresh_dashboard)
        self.dashboard.clean_requested.connect(
            lambda name, q: self.require_login() and self.run_clean([(name, q, "q:" + q)]))
        lay.setContentsMargins(12, 8, 12, 8)
        lay.addWidget(self.dashboard)
        self.action_buttons.append(self.dashboard.refresh_btn)
        return w

    # ---------------------------------------------------------- clean
    def _build_clean_page(self):
        w, lay = page()
        c, cl = card("قواعد التنضيف",
                     "علّم على اللي عايز تنضّفه، ودوس «افحص» عشان تعرف العدد. نتيجة الفحص بتتحفظ، "
                     "ولما تدوس «راجع ونضّف» البرنامج بيستخدمها على طول من غير ما يفحص تاني. "
                     "المسح بينقل الرسايل للـ Trash وتقدر ترجّعها.")
        self.rules_table = table(["القاعدة", "البحث", "العدد"])
        hh = self.rules_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.rules_table.itemChanged.connect(self.on_rule_toggled)
        self.rules_table.cellDoubleClicked.connect(lambda r, c_: self.edit_rule())
        cl.addWidget(self.rules_table, 1)

        tools = QHBoxLayout()
        for text, ic, fn in (("إضافة قاعدة", "mdi6.plus", self.add_rule),
                             ("تعديل", "mdi6.pencil-outline", self.edit_rule),
                             ("حذف القاعدة", "mdi6.delete-outline", self.delete_rule),
                             ("معاينة", "mdi6.eye-outline", self.preview_rule)):
            b = kind(QPushButton(icon(ic, "#2563EB"), " " + text), "ghost")
            b.clicked.connect(fn)
            tools.addWidget(b)
            if fn == self.preview_rule:
                self.preview_btn = b
        tools.addStretch()
        self.scan_info = QLabel("لسه مافحصتش")
        self.scan_info.setObjectName("hint")
        tools.addWidget(self.scan_info)
        cl.addLayout(tools)
        lay.addWidget(c, 1)

        actions = QHBoxLayout()
        self.undo_btn = QPushButton(icon("mdi6.undo", "#0F172A"), " تراجع عن آخر تنضيف")
        self.undo_btn.clicked.connect(self.undo_last)
        actions.addWidget(self.undo_btn)
        actions.addStretch()
        self.count_btn = QPushButton(icon("mdi6.magnify", "#0F172A"), " افحص (إعادة فحص)")
        self.count_btn.clicked.connect(self.scan_rules_now)
        self.report_btn = QPushButton(icon("mdi6.file-document-outline", "#0F172A"),
                                      " ملخص بس (من غير مسح)")
        self.report_btn.clicked.connect(lambda: self.clean_rules(report_only=True))
        self.clean_btn = kind(QPushButton(icon("mdi6.broom", "white"), " راجع ونضّف"), "primary")
        self.clean_btn.clicked.connect(lambda: self.clean_rules())
        for b in (self.count_btn, self.report_btn, self.clean_btn):
            actions.addWidget(b)
        lay.addLayout(actions)
        self.action_buttons += [self.count_btn, self.report_btn, self.clean_btn,
                                self.undo_btn, self.preview_btn]
        return w

    # ---------------------------------------------------------- senders
    def _build_senders_page(self):
        w, lay = page()
        c, cl = card("أكتر المرسلين",
                     "بيفحص آخر رسايلك ويرتّب المرسلين حسب عدد الرسايل. علّم على اللي عايزه "
                     "وتقدر تنضّف رسايلهم، أو تعملهم قاعدة، أو تحميهم.")
        top = QHBoxLayout()
        top.addWidget(QLabel("افحص آخر"))
        self.scan_spin = QSpinBox()
        self.scan_spin.setRange(100, 5000)
        self.scan_spin.setSingleStep(100)
        self.scan_spin.setValue(1000)
        top.addWidget(self.scan_spin)
        top.addWidget(QLabel("رسالة"))
        self.scan_btn = kind(QPushButton(icon("mdi6.magnify", "white"), " افحص"), "primary")
        self.scan_btn.clicked.connect(self.scan_senders)
        top.addWidget(self.scan_btn)
        top.addStretch()
        cl.addLayout(top)
        self.senders_table = table(["الاسم", "الإيميل", "عدد الرسايل"])
        hh = self.senders_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        cl.addWidget(self.senders_table, 1)
        lay.addWidget(c, 1)

        bot = QHBoxLayout()
        as_rule = QPushButton(icon("mdi6.playlist-plus", "#0F172A"), " اعملهم قاعدة")
        protect = QPushButton(icon("mdi6.shield-plus-outline", "#0F172A"), " احميهم")
        clean_now = kind(QPushButton(icon("mdi6.broom", "white"), " راجع ونضّف رسايلهم"), "primary")
        as_rule.clicked.connect(self.senders_to_rule)
        protect.clicked.connect(self.senders_to_protect)
        clean_now.clicked.connect(self.clean_senders_now)
        bot.addWidget(as_rule)
        bot.addWidget(protect)
        bot.addStretch()
        bot.addWidget(clean_now)
        lay.addLayout(bot)
        self.action_buttons += [self.scan_btn, clean_now]
        return w

    # ---------------------------------------------------------- protect
    def _build_protect_page(self):
        w, lay = page()
        p = self.settings.protect
        c, cl = card("قواعد عامة")
        self.p_starred = QCheckBox("ما تمسحش الرسايل اللي عليها نجمة")
        self.p_starred.setChecked(p.get("starred", True))
        self.p_important = QCheckBox("ما تمسحش الرسايل اللي جيميل معلّمها مهمة (Important)")
        self.p_important.setChecked(p.get("important", False))
        cl.addWidget(self.p_starred)
        cl.addWidget(self.p_important)
        age = QHBoxLayout()
        age.addWidget(QLabel("امسح بس الرسايل الأقدم من"))
        self.p_days = QSpinBox()
        self.p_days.setRange(0, 3650)
        self.p_days.setValue(int(p.get("older_than_days", 0)))
        age.addWidget(self.p_days)
        age.addWidget(QLabel("يوم  (صفر = أي تاريخ)"))
        age.addStretch()
        cl.addLayout(age)
        lay.addWidget(c)

        lists = QHBoxLayout()
        c1, l1 = card("مرسلين محميين", "إيميل أو دومين، كل واحد في سطر (مثال: mybank.com)")
        self.p_senders = QPlainTextEdit("\n".join(p.get("senders", [])))
        self.p_senders.setLayoutDirection(Qt.LeftToRight)
        l1.addWidget(self.p_senders)
        c2, l2 = card("كلمات بتحمي الرسالة", "لو الكلمة موجودة في الموضوع، الرسالة مش هتتمسح")
        self.p_keywords = QPlainTextEdit("\n".join(p.get("keywords", [])))
        l2.addWidget(self.p_keywords)
        lists.addWidget(c1)
        lists.addWidget(c2)
        lay.addLayout(lists, 1)
        save = kind(QPushButton(icon("mdi6.content-save-outline", "white"), " حفظ الحماية"), "primary")
        save.clicked.connect(self.save_protect)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(save)
        lay.addLayout(row)
        return w

    # ---------------------------------------------------------- log
    def _build_log_page(self):
        w, lay = page()
        c, cl = card("سجل العمليات", "كل عملية فحص ومسح وتراجع بتتسجل هنا على جهازك بس.")
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        if log_path().exists():
            self.log_view.setPlainText(log_path().read_text(encoding="utf-8"))
        cl.addWidget(self.log_view, 1)
        lay.addWidget(c, 1)
        return w

    # ---------------------------------------------------------- about
    def _build_about_page(self):
        w, lay = page()
        c, cl = card()
        top = QHBoxLayout()
        logo = QLabel()
        pm = QPixmap(str(asset("icon.png")))
        if not pm.isNull():
            logo.setPixmap(pm.scaled(84, 84, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        top.addWidget(logo)
        names = QVBoxLayout()
        t = QLabel(f"{APP_NAME_AR}  ·  {APP_NAME_EN}")
        t.setStyleSheet("font-size:18pt; font-weight:700")
        v = QLabel(f"الإصدار {VERSION}  —  {PUBLISHER}")
        v.setObjectName("muted")
        names.addWidget(t)
        names.addWidget(v)
        top.addLayout(names)
        top.addStretch()
        cl.addLayout(top)
        from dashboard import badge
        for ic, title, text in (
            ("mdi6.laptop", "كل حاجة على جهازك",
             "البرنامج بيكلّم جوجل أو سيرفر إيميلك مباشرة، ومفيش أي سيرفر وسيط، ومفيش بيانات بتتبعت لحد."),
            ("mdi6.delete-restore", "عمره ما بيمسح نهائي",
             "الرسايل بتروح الـ Trash، وتقدر ترجّعها بزرار التراجع."),
            ("mdi6.eye-check-outline", "بتراجع قبل أي مسح",
             "بتشوف ملخص بكل رسالة، وتقدر تشيل منه اللي مش عايزه."),
            ("mdi6.key-outline", "بيانات الدخول محمية",
             "محفوظة على جهازك، والباسوردات متخزنة في Windows Credential Manager."),
        ):
            row = QHBoxLayout()
            row.setSpacing(14)
            row.addWidget(badge(ic, ACCENT, ACCENT_SOFT, 40), 0, Qt.AlignTop)
            col = QVBoxLayout()
            col.setSpacing(0)
            t1 = QLabel(title)
            t1.setStyleSheet("font-weight:700")
            t2 = QLabel(text)
            t2.setObjectName("muted")
            t2.setWordWrap(True)
            col.addWidget(t1)
            col.addWidget(t2)
            row.addLayout(col, 1)
            cl.addLayout(row)
        links = QHBoxLayout()
        pol = kind(QPushButton(icon("mdi6.shield-account-outline", "#2563EB"), " سياسة الخصوصية"), "ghost")
        pol.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(PRIVACY_URL)))
        mail = kind(QPushButton(icon("mdi6.email-outline", "#2563EB"), f" {SUPPORT_EMAIL}"), "ghost")
        mail.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(f"mailto:{SUPPORT_EMAIL}")))
        folder = kind(QPushButton(icon("mdi6.folder-outline", "#2563EB"), " فولدر بيانات البرنامج"), "ghost")
        folder.clicked.connect(lambda: open_file(app_dir()))
        for b in (pol, mail, folder):
            links.addWidget(b)
        links.addStretch()
        cl.addLayout(links)
        lay.addWidget(c)
        lay.addStretch()
        return w

    # ================================================================ helpers
    def log(self, line):
        append_log(line)
        self.log_view.appendPlainText(line)

    def protect_from_ui(self):
        return {
            "starred": self.p_starred.isChecked(),
            "important": self.p_important.isChecked(),
            "older_than_days": self.p_days.value(),
            "senders": [s.strip() for s in self.p_senders.toPlainText().splitlines() if s.strip()],
            "keywords": [s.strip() for s in self.p_keywords.toPlainText().splitlines() if s.strip()],
        }

    def save_protect(self):
        self.settings.protect = self.protect_from_ui()
        self.settings.save()
        self.reset_scan()
        self.refresh_rules_table()
        self.status_lbl.setText("اتحفظت الحماية. نتايج الفحص القديمة اتلغت، افحص تاني.")

    def require_login(self):
        if not self.client.service:
            QMessageBox.information(self, "تسجيل الدخول", "سجّل دخول الأول من الزرار اللي فوق.")
            return False
        return True

    def set_signed_in(self, ok):
        if ok:
            kind_name = "Gmail" if self.client.kind == "gmail" else \
                self.settings.account.get("provider", "IMAP")
            self.account_chip.setText(f"●  {self.client.email}  ·  {kind_name}")
            self.account_chip.setObjectName("chip")
            self.login_btn.setText(" تسجيل خروج")
            self.login_btn.setIcon(icon("mdi6.logout", "#0F172A"))
            kind(self.login_btn, "")
        else:
            self.account_chip.setText("مش مسجّل دخول")
            self.account_chip.setObjectName("chipOff")
            self.login_btn.setText(" تسجيل الدخول")
            self.login_btn.setIcon(icon("mdi6.login", "white"))
            kind(self.login_btn, "primary")
        self.account_chip.style().unpolish(self.account_chip)
        self.account_chip.style().polish(self.account_chip)
        self.refresh_rules_table()

    # ---------------------------------------------------------- scan cache
    def reset_scan(self):
        """Results of the last scan; reused until the user asks to scan again."""
        self.scan = {"key": None, "ids": {}, "headers": {}, "time": None}

    def scan_key(self, protect):
        return (self.client.email, json.dumps(protect, sort_keys=True, ensure_ascii=False))

    def ensure_scan_key(self, protect):
        k = self.scan_key(protect)
        if self.scan["key"] != k:
            self.reset_scan()
            self.scan["key"] = k

    def update_scan_info(self):
        t = self.scan["time"]
        self.scan_info.setText(f"آخر فحص: {t:%H:%M} — بيتستخدم في المسح لحد ما تفحص تاني"
                               if t else "لسه مافحصتش")

    def drop_from_scan(self, ids):
        gone = set(ids)
        for k in list(self.scan["ids"]):
            self.scan["ids"][k] = [i for i in self.scan["ids"][k] if i not in gone]
        for i in gone:
            self.scan["headers"].pop(i, None)

    # ---------------------------------------------------------- worker plumbing
    def start(self, fn, *args, on_done=None, busy_text="شغّال..."):
        if self.worker and self.worker.isRunning():
            self.worker.wait(5000)  # a worker that just emitted its result
        self.worker = Worker(fn, *args)
        self.worker.progress.connect(self.on_progress)
        self.worker.done.connect(lambda res: self.finish(res, on_done))
        self.worker.failed.connect(self.on_failed)
        for b in self.action_buttons + [self.login_btn]:
            b.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.status_lbl.setText(busy_text)
        self.progress.setRange(0, 0)
        self.worker.start()

    def on_progress(self, cur, total, msg):
        if total > 0:
            self.progress.setRange(0, total)
            self.progress.setValue(cur)
            self.progress.setFormat(f"{num(cur)} / {num(total)}")
        else:
            self.progress.setRange(0, 0)
        if msg:
            self.status_lbl.setText(msg)

    def idle(self):
        for b in self.action_buttons + [self.login_btn]:
            b.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.progress.setFormat("")

    def finish(self, res, on_done):
        self.idle()
        if on_done:
            on_done(res)

    def on_failed(self, e):
        self.idle()
        if isinstance(e, MissingCredentials):
            self.ask_for_credentials()
            return
        self.status_lbl.setText("حصل خطأ")
        msg = friendly_error(e)
        self.log(f"خطأ: {msg}")
        QMessageBox.warning(self, "خطأ", msg)

    def cancel_work(self):
        if self.worker:
            self.worker.cancel()
            self.status_lbl.setText("بيوقف بعد الدفعة الحالية...")

    # ---------------------------------------------------------- login
    def toggle_login(self):
        if self.client.service:
            self.client.sign_out()
            self.reset_scan()
            self.update_scan_info()
            self.set_signed_in(False)
            self.log("تسجيل خروج")
            return
        d = AccountDialog(self, self.settings.account)
        if not d.exec():
            return
        acc, password, remember = d.result_account()
        if acc["type"] == "imap" and not (acc["email"] and acc["host"] and password):
            QMessageBox.warning(self, "ناقص", "اكتب الإيميل والـ App Password وسيرفر IMAP.")
            return
        self.settings.account = acc
        self.settings.save()
        self.client = make_client(acc)
        self.reset_scan()
        self.do_login(interactive=True, password=password, remember=remember)

    def do_login(self, interactive, password=None, remember=True):
        def job(w):
            if self.client.kind == "imap":
                return self.client.sign_in(interactive=interactive, password=password,
                                           remember=remember)
            return self.client.sign_in(interactive=interactive)

        def done(email):
            self.set_signed_in(True)
            self.status_lbl.setText("تم تسجيل الدخول")
            self.log(f"دخول: {email}")
            self.load_cached_dashboard()

        self.start(job, on_done=done,
                   busy_text="افتح المتصفح ووافق على الدخول..."
                   if interactive and self.client.kind == "gmail" else "بيدخل...")

    def ask_for_credentials(self):
        QMessageBox.information(
            self, "ملف الربط بجوجل",
            "النسخة دي محتاجة ملف ربط من Google Cloud (credentials.json أو client_secret_....json).\n"
            "اختاره من الشاشة الجاية. الخطوات في ملف اقرأني.")
        path, _ = QFileDialog.getOpenFileName(self, "اختار ملف الربط", "", "JSON (*.json)")
        if not path:
            return
        try:
            data = json.loads(open(path, encoding="utf-8").read())
            if "installed" not in data:
                raise ValueError
        except Exception:
            QMessageBox.warning(self, "خطأ", "الملف ده مش ملف Desktop app من Google Cloud.")
            return
        shutil.copy(path, app_dir() / "credentials.json")
        self.do_login(interactive=True)

    # ---------------------------------------------------------- dashboard
    def dash_cache_path(self):
        return app_dir() / "dashboard.json"

    def load_cached_dashboard(self):
        try:
            d = json.loads(self.dash_cache_path().read_text(encoding="utf-8"))
            if d.get("email") == self.client.email:
                self.dashboard.show_stats(d["stats"], [tuple(x) for x in d["senders"]],
                                          d["email"], datetime.fromisoformat(d["time"]))
        except Exception:
            pass

    def refresh_dashboard(self):
        if not self.require_login():
            return

        def job(w):
            st = self.client.stats(report=lambda m: w.report(0, 0, m))
            senders = self.client.top_senders(
                500, is_cancelled=w.cancelled,
                on_progress=lambda c, t: w.report(c, t, "بيحلل المرسلين..."))
            return st, senders

        def done(res):
            st, senders = res
            now = datetime.now()
            self.dashboard.show_stats(st, senders, self.client.email, now)
            try:
                self.dash_cache_path().write_text(json.dumps(
                    {"email": self.client.email, "time": now.isoformat(),
                     "stats": st, "senders": senders}, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
            self.status_lbl.setText("اللوحة اتحدّثت")

        self.start(job, on_done=done, busy_text="بيجهّز اللوحة...")

    # ---------------------------------------------------------- rules table
    def refresh_rules_table(self):
        t = self.rules_table
        t.blockSignals(True)
        t.setRowCount(len(self.settings.rules))
        for r, rule in enumerate(self.settings.rules):
            ok = self.client.supports(rule["query"])
            name = QTableWidgetItem(rule["name"])
            name.setFlags(name.flags() | Qt.ItemIsUserCheckable)
            name.setCheckState(Qt.Checked if rule.get("enabled") else Qt.Unchecked)
            t.setItem(r, 0, name)
            q = QTableWidgetItem(rule["query"])
            q.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            t.setItem(r, 1, q)
            ids = self.scan["ids"].get(rule["id"])
            cnt = QTableWidgetItem("جيميل بس" if not ok else ("—" if ids is None else num(len(ids))))
            cnt.setTextAlignment(Qt.AlignCenter)
            t.setItem(r, 2, cnt)
            if not ok:
                for col in range(3):
                    t.item(r, col).setForeground(QColor("#94A3B8"))
                    t.item(r, col).setToolTip("القاعدة دي بتشتغل على جيميل بس، وهتتخطّى هنا.")
        t.blockSignals(False)

    def on_rule_toggled(self, item):
        if item.column() == 0:
            self.settings.rules[item.row()]["enabled"] = item.checkState() == Qt.Checked
            self.settings.save()

    def selected_rule(self):
        r = self.rules_table.currentRow()
        if r < 0:
            QMessageBox.information(self, "تنبيه", "اختار قاعدة من الجدول الأول.")
            return None
        return r

    def enabled_rules(self):
        return [r for r in self.settings.rules
                if r.get("enabled") and self.client.supports(r["query"])]

    # ---------------------------------------------------------- scan / preview / clean
    def scan_rules_now(self):
        """Explicit (re)scan — the only place a fresh check happens for rules."""
        if not self.require_login():
            return
        rules = self.enabled_rules()
        if not rules:
            QMessageBox.information(self, "تنبيه", "علّم على قاعدة واحدة على الأقل.")
            return
        protect = self.protect_from_ui()
        self.reset_scan()
        self.ensure_scan_key(protect)

        def job(w):
            res = {}
            for rule in rules:
                if w.cancelled():
                    break
                res[rule["id"]] = self.client.find(
                    rule["query"], protect, is_cancelled=w.cancelled,
                    on_progress=lambda n, name=rule["name"]: w.report(0, 0, f"بيفحص: {name} ({num(n)})"))
            return res

        def done(res):
            self.scan["ids"].update(res)
            self.scan["time"] = datetime.now()
            self.update_scan_info()
            self.refresh_rules_table()
            total = len({i for ids in res.values() for i in ids})
            self.status_lbl.setText(f"الفحص خلص: {num(total)} رسالة")
            self.log(f"فحص: {num(total)} رسالة")

        self.start(job, on_done=done, busy_text="بيفحص...")

    def preview_rule(self):
        if not self.require_login():
            return
        r = self.selected_rule()
        if r is None:
            return
        rule = self.settings.rules[r]
        if not self.client.supports(rule["query"]):
            QMessageBox.information(self, "تنبيه", "القاعدة دي بتشتغل على جيميل بس.")
            return
        protect = self.protect_from_ui()
        self.start(lambda w: self.client.sample(rule["query"], protect, 25),
                   on_done=lambda rows: SampleDialog(self, rule["name"], rows).exec(),
                   busy_text="بيجيب عينة...")

    def run_clean(self, named_queries, report_only=False):
        """named_queries: list of (name, rule_query, cache_key). Uses the saved scan when it
        exists; scans only what was never scanned. Trash happens only after review."""
        protect = self.protect_from_ui()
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
                        on_progress=lambda n, name=name: w.report(0, 0, f"بيفحص: {name} ({num(n)})"))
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
                hdrs = self.client.headers(
                    need, is_cancelled=w.cancelled,
                    on_progress=lambda c, t: w.report(c, t, "بيجهّز الملخص..."))
                if w.cancelled():
                    return None
                self.scan["headers"].update(hdrs)
            return [(i, rule_of[i], self.scan["headers"].get(i, {})) for i in all_ids]

        def confirm(items):
            if self.scan["time"] is None:
                self.scan["time"] = datetime.now()
            self.update_scan_info()
            self.refresh_rules_table()
            if items is None:
                self.status_lbl.setText("اتلغى")
                return
            if not items:
                QMessageBox.information(self, "نضيف", "مفيش رسايل تتمسح. 👌")
                self.status_lbl.setText("مفيش حاجة تتمسح")
                return
            d = ReviewDialog(self, items, protect, report_only=report_only)
            if not d.exec() or report_only:
                self.status_lbl.setText("ماتمسحش حاجة")
                return
            ids = d.selected_ids()
            if not ids:
                self.status_lbl.setText("مفيش رسايل متعلَّمة — ماتمسحش حاجة")
                return
            chosen = set(ids)
            per = {}
            for i, rule, _ in items:
                if i in chosen:
                    per[rule] = per.get(rule, 0) + 1
            self.start(trash_job, ids, per, on_done=trashed, busy_text="بينقل للـ Trash...")

        def trash_job(w, ids, per):
            result, undo = self.client.trash(
                ids, is_cancelled=w.cancelled,
                on_progress=lambda c, t: w.report(c, t, "بينقل للـ Trash..."))
            if result["ok"]:
                last_run_path().write_text(json.dumps(undo), encoding="utf-8")
            return result, per

        def trashed(res):
            result, per = res
            ok, gone, failed = result["ok"], result["gone"], result["failed"]
            self.drop_from_scan(ok + gone)
            self.refresh_rules_table()
            summary = "، ".join(f"{n}: {num(c)}" for n, c in per.items() if c)
            self.log(f"اتنقل {num(len(ok))} رسالة للـ Trash ({summary})"
                     + (f" — {num(len(gone))} كانت اتمسحت قبل كده" if gone else "")
                     + (f" — {num(len(failed))} ما اتنقلتش" if failed else ""))
            msg = f"خلصنا اتنقل {num(len(ok))} رسالة للـ Trash"
            if gone:
                msg += f" ({num(len(gone))} كانت مش موجودة أصلًا)"
            self.status_lbl.setText(msg)
            if failed:
                QMessageBox.information(
                    self, "خلصنا",
                    f"اتنقل {num(len(ok))} رسالة.\n{num(len(failed))} رسالة جوجل ما ردش عليها "
                    "بعد كذا محاولة — اتسابوا زي ما هم، وتقدر تعيد المسح عليهم بعدين.")

        self.start(collect, on_done=confirm, busy_text="بيجهّز الملخص...")

    def clean_rules(self, report_only=False):
        if not self.require_login():
            return
        rules = self.enabled_rules()
        if not rules:
            QMessageBox.information(self, "تنبيه", "علّم على قاعدة واحدة على الأقل.")
            return
        self.run_clean([(r["name"], r["query"], r["id"]) for r in rules], report_only=report_only)

    def undo_last(self):
        if not self.require_login():
            return
        p = last_run_path()
        if not p.exists():
            QMessageBox.information(self, "تراجع", "مفيش تنضيف سابق أرجّعه.")
            return
        undo = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(undo, list):  # file from the first version (Gmail ids)
            undo = {"kind": "gmail", "ids": undo, "count": len(undo)}
        if undo.get("kind") != self.client.kind or (
                undo.get("email") and undo["email"] != self.client.email):
            QMessageBox.information(
                self, "تراجع",
                f"آخر تنضيف كان على إيميل تاني ({undo.get('email', 'Gmail')}). ادخل بيه الأول.")
            return
        total = undo.get("count", 0)
        if QMessageBox.question(self, "تراجع",
                                f"أرجّع {num(total)} رسالة من الـ Trash؟") != QMessageBox.Yes:
            return

        def job(w):
            return self.client.untrash(
                undo, is_cancelled=w.cancelled,
                on_progress=lambda c, t: w.report(c, t, "بيرجّع الرسايل..."))

        def done(n):
            p.unlink(missing_ok=True)
            self.reset_scan()
            self.update_scan_info()
            self.refresh_rules_table()
            self.log(f"تراجع: رجع {num(n)} رسالة")
            self.status_lbl.setText(f"رجع {num(n)} رسالة")

        self.start(job, on_done=done, busy_text="بيرجّع الرسايل...")

    # ---------------------------------------------------------- rule editing
    def add_rule(self):
        d = RuleDialog(self)
        if d.exec() and d.name.text().strip() and d.query.text().strip():
            self.settings.rules.append(new_rule(d.name.text().strip(), d.query.text().strip()))
            self.settings.save()
            self.refresh_rules_table()

    def edit_rule(self):
        r = self.selected_rule()
        if r is None:
            return
        rule = self.settings.rules[r]
        d = RuleDialog(self, rule["name"], rule["query"])
        if d.exec() and d.name.text().strip() and d.query.text().strip():
            rule["name"], rule["query"] = d.name.text().strip(), d.query.text().strip()
            self.scan["ids"].pop(rule["id"], None)
            self.settings.save()
            self.refresh_rules_table()

    def delete_rule(self):
        r = self.selected_rule()
        if r is None:
            return
        name = self.settings.rules[r]["name"]
        if QMessageBox.question(self, "حذف", f"أحذف قاعدة «{name}»؟") == QMessageBox.Yes:
            self.scan["ids"].pop(self.settings.rules[r]["id"], None)
            del self.settings.rules[r]
            self.settings.save()
            self.refresh_rules_table()

    # ---------------------------------------------------------- senders
    def scan_senders(self):
        if not self.require_login():
            return
        n = self.scan_spin.value()

        def job(w):
            return self.client.top_senders(
                n, is_cancelled=w.cancelled,
                on_progress=lambda c, t: w.report(c, t, "بيفحص المرسلين..."))

        def done(rows):
            t = self.senders_table
            t.setRowCount(len(rows))
            for r, (name, addr, count) in enumerate(rows):
                it = QTableWidgetItem(name or addr)
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(Qt.Unchecked)
                t.setItem(r, 0, it)
                a = QTableWidgetItem(addr)
                a.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                t.setItem(r, 1, a)
                c = QTableWidgetItem()
                c.setData(Qt.DisplayRole, count)
                c.setTextAlignment(Qt.AlignCenter)
                t.setItem(r, 2, c)
            self.status_lbl.setText(f"لقيت {len(rows)} مرسل")

        self.start(job, on_done=done, busy_text="بيفحص المرسلين...")

    def checked_senders(self):
        t = self.senders_table
        out = [t.item(r, 1).text() for r in range(t.rowCount())
               if t.item(r, 0).checkState() == Qt.Checked]
        if not out:
            QMessageBox.information(self, "تنبيه", "علّم على مرسل واحد على الأقل.")
        return out

    def senders_to_rule(self):
        s = self.checked_senders()
        if not s:
            return
        q = "from:(" + " OR ".join(s) + ")"
        name = s[0] if len(s) == 1 else f"{len(s)} مرسلين ({s[0]}...)"
        self.settings.rules.append(new_rule(name, q))
        self.settings.save()
        self.refresh_rules_table()
        self.go("clean")
        self.status_lbl.setText("اتضافت القاعدة")

    def senders_to_protect(self):
        s = self.checked_senders()
        if not s:
            return
        cur = [x.strip() for x in self.p_senders.toPlainText().splitlines() if x.strip()]
        for a in s:
            if a not in cur:
                cur.append(a)
        self.p_senders.setPlainText("\n".join(cur))
        self.save_protect()
        self.status_lbl.setText(f"اتضاف {len(s)} للحماية")

    def clean_senders_now(self):
        if not self.require_login():
            return
        s = self.checked_senders()
        if not s:
            return
        self.run_clean([(a, f"from:{a}", "q:from:" + a) for a in s])


# ---------------------------------------------------------------- auto mode
def run_auto():
    """InboxSweep.exe --auto : clean enabled rules without UI (for Task Scheduler)."""
    settings = Settings()
    client = make_client(settings.account)
    try:
        client.sign_in(interactive=False)
        all_ids, seen, per, rule_of = [], set(), {}, {}
        for rule in [r for r in settings.rules
                     if r.get("enabled") and client.supports(r["query"])]:
            ids = client.find(rule["query"], settings.protect)
            new = [i for i in ids if i not in seen]
            seen.update(new)
            all_ids.extend(new)
            per[rule["name"]] = len(new)
            for i in new:
                rule_of[i] = rule["name"]
        report = ""
        moved = 0
        if all_ids:
            hdrs = client.headers(all_ids)
            report = write_report(client.email,
                                  [(rule_of[i], hdrs.get(i, {})) for i in all_ids],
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


def self_test():
    """InboxSweep.exe --selftest : build the whole UI offscreen and exit (used by CI)."""
    import os
    import traceback
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    out = app_dir() / "selftest.txt"
    try:
        app = QApplication(sys.argv)
        app.setStyleSheet(stylesheet())
        app.setWindowIcon(QIcon(str(asset("icon.png"))))
        win = MainWindow()
        for i in range(len(NAV)):
            win.nav.setCurrentRow(i)
            app.processEvents()
        assert not icon("mdi6.broom").isNull(), "icons missing"
        assert asset("icon.png").exists(), "assets missing"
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
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME_EN)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(stylesheet())
    app.setWindowIcon(QIcon(str(asset("icon.png"))))
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
