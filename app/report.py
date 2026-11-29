"""Excel report of the messages a cleanup is about to move to Trash."""
from collections import Counter
from datetime import datetime
from email.utils import parseaddr, parsedate_to_datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from rules import app_dir

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=14)


def reports_dir() -> Path:
    docs = Path.home() / "Documents"
    base = docs if docs.exists() else app_dir()
    p = base / "GmailCleaner Reports"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _date(v):
    try:
        d = parsedate_to_datetime(v)
        return d.replace(tzinfo=None) if d else None
    except Exception:
        return None


def _header_row(ws, row, labels):
    for c, label in enumerate(labels, 1):
        cell = ws.cell(row=row, column=c, value=label)
        cell.fill, cell.font = HEADER_FILL, HEADER_FONT
        cell.alignment = Alignment(horizontal="center")


def _widths(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def write_report(account, items, per_rule, protect, path=None) -> Path:
    """items: list of (rule_name, headers_dict). Returns the saved file path."""
    wb = Workbook()

    # ---------------- summary sheet
    ws = wb.active
    ws.title = "الملخص"
    ws.sheet_view.rightToLeft = True
    ws["A1"] = "تقرير الرسايل اللي هتتنقل للـ Trash"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = f"الإيميل: {account}"
    ws["A3"] = f"التاريخ: {datetime.now():%Y-%m-%d %H:%M}"
    ws["A4"] = f"الإجمالي: {len(items):,} رسالة"
    ws["A4"].font = Font(bold=True, size=12)

    row = 6
    ws.cell(row=row, column=1, value="حسب القاعدة").font = Font(bold=True)
    row += 1
    _header_row(ws, row, ["القاعدة", "عدد الرسايل"])
    for name, count in per_rule.items():
        if count:
            row += 1
            ws.cell(row=row, column=1, value=name)
            ws.cell(row=row, column=2, value=count)

    senders, names = Counter(), {}
    dates = []
    for _, h in items:
        n, a = parseaddr(h.get("From", ""))
        a = a.lower() or h.get("From", "")
        senders[a] += 1
        if n and a not in names:
            names[a] = n
        d = _date(h.get("Date", ""))
        if d:
            dates.append(d)
    if dates:
        row += 2
        ws.cell(row=row, column=1, value="أقدم رسالة")
        ws.cell(row=row, column=2, value=min(dates)).number_format = "yyyy-mm-dd"
        row += 1
        ws.cell(row=row, column=1, value="أحدث رسالة")
        ws.cell(row=row, column=2, value=max(dates)).number_format = "yyyy-mm-dd"

    row += 2
    ws.cell(row=row, column=1, value="أكتر المرسلين").font = Font(bold=True)
    row += 1
    _header_row(ws, row, ["المرسل", "عدد الرسايل", "الإيميل"])
    for addr, count in senders.most_common(50):
        row += 1
        ws.cell(row=row, column=1, value=names.get(addr, addr))
        ws.cell(row=row, column=2, value=count)
        ws.cell(row=row, column=3, value=addr)

    row += 2
    ws.cell(row=row, column=1, value="محمي ومش هيتمسح").font = Font(bold=True)
    prot = []
    if protect.get("starred", True):
        prot.append("الرسايل اللي عليها نجمة")
    if protect.get("important"):
        prot.append("الرسايل المهمة (Important)")
    if int(protect.get("older_than_days") or 0):
        prot.append(f"أي رسالة أحدث من {protect['older_than_days']} يوم")
    if protect.get("senders"):
        prot.append("المرسلين: " + "، ".join(protect["senders"]))
    if protect.get("keywords"):
        prot.append("كلمات في الموضوع: " + "، ".join(protect["keywords"]))
    for p in prot:
        row += 1
        ws.cell(row=row, column=1, value="• " + p)
    _widths(ws, [45, 14, 40])

    # ---------------- detail sheet
    ws2 = wb.create_sheet("كل الرسايل")
    ws2.sheet_view.rightToLeft = True
    _header_row(ws2, 1, ["القاعدة", "التاريخ", "المرسل", "الإيميل", "الموضوع"])
    rows = []
    for rule, h in items:
        n, a = parseaddr(h.get("From", ""))
        rows.append((rule, _date(h.get("Date", "")), n or a, a.lower(), h.get("Subject", "")))
    rows.sort(key=lambda r: r[1] or datetime.min, reverse=True)
    for r, (rule, d, n, a, s) in enumerate(rows, 2):
        ws2.cell(row=r, column=1, value=rule)
        c = ws2.cell(row=r, column=2, value=d)
        c.number_format = "yyyy-mm-dd hh:mm"
        ws2.cell(row=r, column=3, value=n)
        ws2.cell(row=r, column=4, value=a)
        ws2.cell(row=r, column=5, value=s)
    ws2.freeze_panes = "A2"
    ws2.auto_filter.ref = f"A1:E{max(len(rows) + 1, 2)}"
    _widths(ws2, [30, 17, 28, 34, 70])

    if path is None:
        path = reports_dir() / f"تقرير_التنضيف_{datetime.now():%Y-%m-%d_%H%M}.xlsx"
    wb.save(path)
    return Path(path)
