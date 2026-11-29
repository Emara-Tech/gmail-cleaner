"""Dialogs: account chooser, rule editor, sample preview, review before cleaning."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
    QSpinBox, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from common import num, open_file
from imap_service import PROVIDERS
from report import write_report
from theme import icon, kind


# ---------------------------------------------------------------- dialogs
GMAIL_CHOICE = "Gmail (جيميل)"
OUTLOOK_CHOICE = "Outlook / Hotmail / Live"


class AccountDialog(QDialog):
    def __init__(self, parent=None, current=None):
        super().__init__(parent)
        self.setWindowTitle("اختار الإيميل")
        cur = current or {}
        form = QFormLayout(self)
        self.kind = QComboBox()
        self.kind.addItems([GMAIL_CHOICE, *PROVIDERS.keys(), OUTLOOK_CHOICE])
        form.addRow("نوع الإيميل:", self.kind)
        self.email = QLineEdit(cur.get("email", ""))
        self.email.setLayoutDirection(Qt.LeftToRight)
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setLayoutDirection(Qt.LeftToRight)
        self.host = QLineEdit(cur.get("host", ""))
        self.host.setLayoutDirection(Qt.LeftToRight)
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(int(cur.get("port") or 993))
        self.remember = QCheckBox("افتكر الباسورد (بيتحفظ مشفّر في ويندوز)")
        self.remember.setChecked(True)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet("color:#555")
        self.rows = [("الإيميل:", self.email), ("App Password:", self.password),
                     ("سيرفر IMAP:", self.host), ("Port:", self.port)]
        for label, w in self.rows:
            form.addRow(label, w)
        form.addRow(self.remember)
        form.addRow(self.hint)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok = bb.button(QDialogButtonBox.Ok)
        self.ok.setText("دخول")
        kind(self.ok, "primary")
        bb.button(QDialogButtonBox.Cancel).setText("إلغاء")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        form.addRow(bb)
        self.form = form
        self.kind.currentTextChanged.connect(self.on_kind)
        if cur.get("type") == "imap" and cur.get("provider") in PROVIDERS:
            self.kind.setCurrentText(cur["provider"])
        self.on_kind(self.kind.currentText())
        self.resize(520, 300)

    def on_kind(self, text):
        is_gmail = text == GMAIL_CHOICE
        is_outlook = text == OUTLOOK_CHOICE
        for label, w in self.rows:
            w.setVisible(not (is_gmail or is_outlook))
            self.form.labelForField(w).setVisible(not (is_gmail or is_outlook))
        self.remember.setVisible(not (is_gmail or is_outlook))
        self.ok.setEnabled(not is_outlook)
        if is_gmail:
            self.hint.setText("هيفتح المتصفح وتوافق على الدخول بحساب جوجل.")
        elif is_outlook:
            self.hint.setText(
                "مايكروسوفت قفلت الدخول بالباسورد على Outlook/Hotmail من سبتمبر 2024، "
                "ومحتاج دخول بحساب مايكروسوفت (OAuth). الدعم ده لسه مش موجود في البرنامج.")
        else:
            host, port, how = PROVIDERS[text]
            if host:
                self.host.setText(host)
                self.port.setValue(port)
            self.hint.setText("مش الباسورد العادي — اعمل App Password من:\n" + how +
                              "\n(لازم التحقق بخطوتين يكون متفعّل)")

    def result_account(self):
        text = self.kind.currentText()
        if text == GMAIL_CHOICE:
            return {"type": "gmail"}, None, False
        acc = {"type": "imap", "provider": text, "email": self.email.text().strip(),
               "host": self.host.text().strip(), "port": self.port.value()}
        return acc, self.password.text().replace(" ", ""), self.remember.isChecked()


def polish_tables(widget):
    for t in widget.findChildren(QTableWidget):
        t.verticalHeader().setVisible(False)
        t.setAlternatingRowColors(True)
        t.setShowGrid(False)
        t.verticalHeader().setDefaultSectionSize(34)


class ReviewDialog(QDialog):
    """Shows what is about to be trashed; lets the user untick messages/senders."""

    def __init__(self, parent, items, protect, report_only=False):
        super().__init__(parent)
        from collections import Counter
        from email.utils import parseaddr, parsedate_to_datetime
        self.setWindowTitle("ملخص اللي هيتمسح" if not report_only else "ملخص (من غير مسح)")
        self.items, self.protect = items, protect
        self.rows = []  # (id, rule, date, name, addr, subject)
        for mid, rule, h in items:
            n, a = parseaddr(h.get("From", ""))
            try:
                d = parsedate_to_datetime(h.get("Date", "")).replace(tzinfo=None)
            except Exception:
                d = None
            self.rows.append((mid, rule, d, n or a, a.lower(), h.get("Subject", "")))
        self.rows.sort(key=lambda r: r[2] or __import__("datetime").datetime.min, reverse=True)

        lay = QVBoxLayout(self)
        self.title = QLabel()
        self.title.setStyleSheet("font-size:15pt; font-weight:700")
        lay.addWidget(self.title)
        hint = QLabel("شيل العلامة من أي رسالة أو مرسل مش عايز تمسحه. "
                      "اللي هيتمسح بيروح الـ Trash وتقدر ترجّعه.")
        hint.setObjectName("hint")
        lay.addWidget(hint)

        tabs = QTabWidget()
        lay.addWidget(tabs)

        # --- summary tab
        sw = QWidget()
        sl = QHBoxLayout(sw)
        left = QVBoxLayout()
        left.addWidget(QLabel("حسب القاعدة:"))
        self.rule_table = QTableWidget(0, 2)
        self.rule_table.setHorizontalHeaderLabels(["القاعدة", "العدد"])
        self.rule_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.rule_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        left.addWidget(self.rule_table)
        dates = [r[2] for r in self.rows if r[2]]
        if dates:
            left.addWidget(QLabel(f"من {min(dates):%Y-%m-%d}  لحد  {max(dates):%Y-%m-%d}"))
        right = QVBoxLayout()
        right.addWidget(QLabel("المرسلين (شيل العلامة عشان تحمي كل رسايل المرسل):"))
        counts, names = Counter(r[4] for r in self.rows), {}
        for r in self.rows:
            names.setdefault(r[4], r[3])
        self.sender_table = QTableWidget(len(counts), 3)
        self.sender_table.setHorizontalHeaderLabels(["المرسل", "الإيميل", "العدد"])
        hh = self.sender_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        self.sender_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for r, (addr, c) in enumerate(counts.most_common()):
            it = QTableWidgetItem(names.get(addr) or addr)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked)
            it.setData(Qt.UserRole, addr)
            self.sender_table.setItem(r, 0, it)
            a = QTableWidgetItem(addr)
            a.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.sender_table.setItem(r, 1, a)
            ci = QTableWidgetItem()
            ci.setData(Qt.DisplayRole, c)
            self.sender_table.setItem(r, 2, ci)
        self.sender_table.itemChanged.connect(self.on_sender_toggled)
        right.addWidget(self.sender_table)
        sl.addLayout(left, 2)
        sl.addLayout(right, 3)
        tabs.addTab(sw, "الملخص")

        # --- messages tab
        mw = QWidget()
        ml = QVBoxLayout(mw)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("دوّر في المرسل أو الموضوع...")
        self.search.textChanged.connect(self.apply_filter)
        all_btn, none_btn = QPushButton("علّم الكل"), QPushButton("شيل الكل")
        all_btn.clicked.connect(lambda: self.set_visible_checked(True))
        none_btn.clicked.connect(lambda: self.set_visible_checked(False))
        top.addWidget(self.search, 1)
        top.addWidget(all_btn)
        top.addWidget(none_btn)
        ml.addLayout(top)
        self.msg_table = QTableWidget(len(self.rows), 4)
        self.msg_table.setHorizontalHeaderLabels(["التاريخ", "المرسل", "الموضوع", "القاعدة"])
        hh = self.msg_table.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        self.msg_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.msg_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        for r, (mid, rule, d, n, a, s) in enumerate(self.rows):
            it = QTableWidgetItem(f"{d:%Y-%m-%d}" if d else "")
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked)
            it.setData(Qt.UserRole, mid)
            self.msg_table.setItem(r, 0, it)
            sender = QTableWidgetItem(n)
            sender.setToolTip(a)
            self.msg_table.setItem(r, 1, sender)
            self.msg_table.setItem(r, 2, QTableWidgetItem(s))
            self.msg_table.setItem(r, 3, QTableWidgetItem(rule))
        self.msg_table.resizeColumnToContents(0)
        self.msg_table.setColumnWidth(1, 200)
        self.msg_table.itemChanged.connect(lambda *_: self.refresh_counts())
        ml.addWidget(self.msg_table)
        tabs.addTab(mw, f"كل الرسايل ({num(len(self.rows))})")

        # --- buttons
        bot = QHBoxLayout()
        excel = kind(QPushButton("حفظ نسخة Excel"), "ghost")
        excel.clicked.connect(self.save_excel)
        bot.addWidget(excel)
        bot.addStretch()
        self.ok_btn = kind(QPushButton(), "danger")
        self.ok_btn.setIcon(icon("mdi6.delete-outline", "white"))
        self.ok_btn.clicked.connect(self.accept)
        cancel = QPushButton("قفل" if report_only else "إلغاء")
        cancel.clicked.connect(self.reject)
        if not report_only:
            bot.addWidget(self.ok_btn)
        bot.addWidget(cancel)
        lay.addLayout(bot)
        self.report_only = report_only
        self.refresh_counts()
        polish_tables(self)
        self.resize(1000, 620)

    def selected_ids(self):
        t = self.msg_table
        return [t.item(r, 0).data(Qt.UserRole) for r in range(t.rowCount())
                if t.item(r, 0).checkState() == Qt.Checked]

    def refresh_counts(self):
        chosen = set(self.selected_ids())
        per = {}
        for mid, rule, *_ in self.rows:
            if mid in chosen:
                per[rule] = per.get(rule, 0) + 1
        self.rule_table.setRowCount(len(per))
        for r, (rule, c) in enumerate(sorted(per.items(), key=lambda x: -x[1])):
            self.rule_table.setItem(r, 0, QTableWidgetItem(rule))
            ci = QTableWidgetItem()
            ci.setData(Qt.DisplayRole, c)
            self.rule_table.setItem(r, 1, ci)
        n, total = len(chosen), len(self.rows)
        verb = "هيتمسح" if not self.report_only else "هيتمسح لو نضّفت"
        self.title.setText(f"{verb}: {num(n)} رسالة" +
                           (f"  (شلت {num(total - n)})" if n != total else ""))
        self.ok_btn.setText(f" امسح {num(n)} رسالة")
        self.ok_btn.setEnabled(n > 0)

    def on_sender_toggled(self, item):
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

    def apply_filter(self, text):
        text = text.strip().lower()
        for r, row in enumerate(self.rows):
            hay = f"{row[3]} {row[4]} {row[5]}".lower()
            self.msg_table.setRowHidden(r, bool(text) and text not in hay)

    def set_visible_checked(self, on):
        t = self.msg_table
        t.blockSignals(True)
        for r in range(t.rowCount()):
            if not t.isRowHidden(r):
                t.item(r, 0).setCheckState(Qt.Checked if on else Qt.Unchecked)
        t.blockSignals(False)
        self.refresh_counts()

    def save_excel(self):
        chosen = set(self.selected_ids())
        items = [(rule, h) for mid, rule, h in self.items if mid in chosen]
        per = {}
        for rule, _ in items:
            per[rule] = per.get(rule, 0) + 1
        path = write_report(self.parent().client.email, items, per, self.protect)
        open_file(path)


class RuleDialog(QDialog):
    def __init__(self, parent=None, name="", query=""):
        super().__init__(parent)
        self.setWindowTitle("قاعدة تنضيف")
        self.name = QLineEdit(name)
        self.query = QLineEdit(query)
        self.query.setLayoutDirection(Qt.LeftToRight)
        self.query.setPlaceholderText("مثال: from:noon.com  أو  subject:offer older_than:30d")
        form = QFormLayout(self)
        form.addRow("الاسم:", self.name)
        form.addRow("بحث جيميل:", self.query)
        hint = QLabel("أي بحث بتكتبه في خانة البحث في جيميل ينفع هنا.")
        hint.setStyleSheet("color:#666")
        form.addRow(hint)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("حفظ")
        bb.button(QDialogButtonBox.Cancel).setText("إلغاء")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        form.addRow(bb)
        self.resize(560, 160)


class SampleDialog(QDialog):
    def __init__(self, parent, title, rows):
        super().__init__(parent)
        self.setWindowTitle(f"معاينة: {title}")
        lay = QVBoxLayout(self)
        t = QTableWidget(len(rows), 3)
        t.setHorizontalHeaderLabels(["من", "الموضوع", "التاريخ"])
        for r, h in enumerate(rows):
            for c, k in enumerate(("From", "Subject", "Date")):
                t.setItem(r, c, QTableWidgetItem(h.get(k, "")))
        t.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        lay.addWidget(QLabel(f"أحدث {len(rows)} رسالة هتتمسح بالقاعدة دي:"))
        lay.addWidget(t)
        close = QPushButton("قفل")
        close.clicked.connect(self.accept)
        lay.addWidget(close)
        polish_tables(self)
        self.resize(900, 500)


