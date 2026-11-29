"""Generic IMAP mailbox access (Yahoo, iCloud, AOL, Zoho, GMX, company mail...).

Exposes the same interface as GmailClient so the UI can use either.
"""
import imaplib
import re
import ssl
from collections import Counter
from datetime import date, timedelta
from email.header import decode_header, make_header
from email.utils import parseaddr

KEYRING_SERVICE = "GmailCleaner-IMAP"

# name -> (host, port, where to get an app password)
PROVIDERS = {
    "Yahoo": ("imap.mail.yahoo.com", 993,
              "Yahoo: Account Info ← Account Security ← Generate app password"),
    "iCloud": ("imap.mail.me.com", 993,
               "appleid.apple.com ← Sign-In and Security ← App-Specific Passwords"),
    "AOL": ("imap.aol.com", 993,
            "AOL: Account Security ← Generate app password"),
    "Zoho": ("imap.zoho.com", 993,
             "Zoho: My Account ← Security ← App Passwords"),
    "GMX": ("imap.gmx.com", 993,
            "GMX: Settings ← POP3 & IMAP ← فعّل IMAP"),
    "Yandex": ("imap.yandex.com", 993,
               "Yandex ID ← Security ← App passwords"),
    "إيميل شركة / سيرفر تاني": ("", 993,
                                 "اسأل الـ IT عن عنوان سيرفر IMAP"),
}

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

TRASH_NAMES = ["Trash", "Deleted Messages", "Deleted Items", "Deleted",
               "Bin", "INBOX.Trash", "INBOX/Trash", "Papierkorb"]


class UnsupportedRule(Exception):
    pass


# ------------------------------------------------------------------ helpers
def _imap_date(days_ago: int) -> str:
    d = date.today() - timedelta(days=days_ago)
    return f"{d.day:02d}-{MONTHS[d.month - 1]}-{d.year}"


def _duration_days(v: str) -> int:
    m = re.fullmatch(r"(\d+)([dmy])", v.strip().lower())
    if not m:
        raise UnsupportedRule(f"مدة مش مفهومة: {v}")
    n, unit = int(m.group(1)), m.group(2)
    return n * {"d": 1, "m": 30, "y": 365}[unit]


def _q(v: str) -> str:
    v = v.strip().strip('"')
    if not v.isascii():
        raise UnsupportedRule("البحث في الإيميلات دي لازم يكون بحروف إنجليزي "
                              f"(الكلمة: {v}). الكلمات العربي تنفع في الحماية بس.")
    return '"' + v.replace("\\", "").replace('"', "") + '"'


def _or_chain(items):
    if len(items) == 1:
        return items[0]
    return f"OR {items[0]} {_or_chain(items[1:])}"


TOKEN = re.compile(r'(-?)(\w+):\(([^)]*)\)|(-?)(\w+):("[^"]*"|\S+)|(-?)("[^"]*"|\S+)')


def translate(rule_query: str) -> list:
    """Translate a small Gmail-style query into IMAP SEARCH criteria."""
    crit = []
    for m in TOKEN.finditer(rule_query.strip()):
        if m.group(2):  # key:(a OR b)
            neg, key = m.group(1), m.group(2).lower()
            values = [v for v in re.split(r"\s+OR\s+|\s+", m.group(3)) if v and v != "OR"]
        elif m.group(5):  # key:value
            neg, key = m.group(4), m.group(5).lower()
            values = [m.group(6)]
        else:  # bare word
            neg, key, values = m.group(7), "text", [m.group(8)]
            if values[0].upper() in ("OR", "AND"):
                continue
        if key in ("from", "to", "subject", "text"):
            imap_key = {"from": "FROM", "to": "TO", "subject": "SUBJECT", "text": "TEXT"}[key]
            parts = [f"{imap_key} {_q(v)}" for v in values]
            c = _or_chain(parts)
            if len(parts) > 1:
                c = f"({c})"
        elif key == "older_than":
            c = f"BEFORE {_imap_date(_duration_days(values[0]))}"
        elif key == "newer_than":
            c = f"SINCE {_imap_date(_duration_days(values[0]))}"
        elif key == "is":
            v = values[0].lower()
            c = {"unread": "UNSEEN", "read": "SEEN", "starred": "FLAGGED"}.get(v)
            if not c:
                raise UnsupportedRule(f"is:{v} مش مدعوم هنا")
        elif key == "category":
            raise UnsupportedRule("تبويبات Promotions وSocial موجودة في جيميل بس")
        else:
            raise UnsupportedRule(f"{key}: مش مدعوم في الإيميلات دي")
        crit.append(f"NOT {c}" if neg else c)
    if not crit:
        raise UnsupportedRule("القاعدة فاضية")
    return crit


def supports(rule_query: str) -> bool:
    try:
        translate(rule_query)
        return True
    except UnsupportedRule:
        return False


def _decode(v: str) -> str:
    try:
        return str(make_header(decode_header(v)))
    except Exception:
        return v


def _protected(hdrs: dict, protect: dict) -> bool:
    _, addr = parseaddr(hdrs.get("From", ""))
    addr = addr.lower()
    for s in protect.get("senders", []):
        s = s.strip().lower()
        if s and (addr == s or addr.endswith("@" + s) or addr.endswith("." + s) or s in addr):
            return True
    subj = hdrs.get("Subject", "").lower()
    for k in protect.get("keywords", []):
        k = k.strip().lower()
        if k and k in subj:
            return True
    return False


def _compress(uids):
    """['1','2','3','7'] -> '1:3,7' (keeps commands short)."""
    nums = sorted({int(u) for u in uids})
    out, start, prev = [], None, None
    for n in nums:
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            out.append(f"{start}:{prev}" if start != prev else str(start))
            start = prev = n
    if start is not None:
        out.append(f"{start}:{prev}" if start != prev else str(start))
    return ",".join(out)


def _chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


# ------------------------------------------------------------------ client
class ImapClient:
    kind = "imap"

    def __init__(self, account: dict):
        self.account = dict(account)
        self.email = account.get("email")
        self.conn = None
        self.trash_folder = None
        self.service = None  # truthy when connected (UI checks this)

    # ---------- auth ----------
    @staticmethod
    def _keyring():
        try:
            import keyring
            return keyring
        except Exception:
            return None

    def saved_password(self):
        kr = self._keyring()
        if not kr or not self.email:
            return None
        try:
            return kr.get_password(KEYRING_SERVICE, self.email)
        except Exception:
            return None

    def has_saved_login(self) -> bool:
        return bool(self.saved_password())

    def sign_in(self, interactive=True, password=None, remember=True) -> str:
        pw = password or self.saved_password()
        if not pw:
            raise RuntimeError("محتاج الباسورد (App Password) للإيميل ده.")
        self._connect(pw)
        if password and remember:
            kr = self._keyring()
            if kr:
                try:
                    kr.set_password(KEYRING_SERVICE, self.email, password)
                except Exception:
                    pass
        self._password = pw
        self.service = True
        return self.email

    def _connect(self, pw):
        host, port = self.account["host"], int(self.account.get("port") or 993)
        ctx = ssl.create_default_context()
        conn = imaplib.IMAP4_SSL(host, port, ssl_context=ctx, timeout=60)
        try:
            conn.login(self.email, pw)
        except imaplib.IMAP4.error as e:
            raise RuntimeError(
                "الدخول اترفض. اتأكد إنك مستخدم App Password مش الباسورد العادي، "
                f"وإن IMAP متفعّل في إعدادات الإيميل. ({e})") from None
        self.conn = conn
        self.trash_folder = self._find_trash()
        self._select("INBOX")

    def _ensure(self):
        try:
            self.conn.noop()
        except Exception:
            self._connect(self._password)

    def sign_out(self):
        kr = self._keyring()
        if kr and self.email:
            try:
                kr.delete_password(KEYRING_SERVICE, self.email)
            except Exception:
                pass
        try:
            if self.conn:
                self.conn.logout()
        except Exception:
            pass
        self.conn = None
        self.service = None

    # ---------- folders ----------
    def _select(self, folder):
        typ, _ = self.conn.select(self._quote_folder(folder))
        if typ != "OK":
            raise RuntimeError(f"مش قادر أفتح فولدر {folder}")

    @staticmethod
    def _quote_folder(name):
        return '"' + name.replace('"', '\\"') + '"'

    def _find_trash(self):
        typ, data = self.conn.list()
        names = []
        for line in data or []:
            if not line:
                continue
            s = line.decode(errors="replace") if isinstance(line, bytes) else str(line)
            m = re.match(r'\((?P<flags>[^)]*)\)\s+(?P<delim>"[^"]*"|NIL)\s+(?P<name>.+)$', s)
            if not m:
                continue
            name = m.group("name").strip()
            if name.startswith('"') and name.endswith('"'):
                name = name[1:-1].replace('\\"', '"')
            names.append(name)
            if "\\trash" in m.group("flags").lower():
                return name
        lower = {n.lower(): n for n in names}
        for cand in TRASH_NAMES:
            if cand.lower() in lower:
                return lower[cand.lower()]
        raise RuntimeError("مش لاقي فولدر الـ Trash في الإيميل ده.")

    # ---------- search ----------
    def supports(self, rule_query):
        return supports(rule_query)

    def _search(self, criteria):
        self._ensure()
        self._select("INBOX")
        typ, data = self.conn.uid("SEARCH", None, *criteria)
        if typ != "OK":
            raise RuntimeError(f"البحث فشل: {data}")
        return [u.decode() for u in (data[0] or b"").split()]

    def _fetch_headers(self, uids, on_progress=None, is_cancelled=None):
        out, done = {}, 0
        for chunk in _chunks(uids, 400):
            if is_cancelled and is_cancelled():
                break
            typ, data = self.conn.uid(
                "FETCH", _compress(chunk),
                "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            for part in data or []:
                if not isinstance(part, tuple):
                    continue
                m = re.search(rb"UID (\d+)", part[0])
                if not m:
                    continue
                hdrs = {}
                raw = part[1].decode("utf-8", errors="replace")
                raw = re.sub(r"\r?\n[ \t]+", " ", raw)  # unfold
                for line in raw.splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        hdrs[k.strip().title()] = _decode(v.strip())
                out[m.group(1).decode()] = hdrs
            done += len(chunk)
            if on_progress:
                on_progress(done, len(uids))
        return out

    # ---------- dashboard ----------
    def _folders(self):
        typ, data = self.conn.list()
        out = []
        for line in data or []:
            s = line.decode(errors="replace") if isinstance(line, bytes) else str(line)
            m = re.match(r'\((?P<flags>[^)]*)\)\s+(?P<delim>"[^"]*"|NIL)\s+(?P<name>.+)$', s)
            if not m or "\\noselect" in m.group("flags").lower():
                continue
            name = m.group("name").strip()
            if name.startswith('"') and name.endswith('"'):
                name = name[1:-1].replace('\\"', '"')
            out.append((name, m.group("flags").lower()))
        return out

    def stats(self, report=lambda msg: None):
        self._ensure()
        report("st.loading_dashboard")
        folders = []
        for name, flags in self._folders():
            typ, data = self.conn.status(self._quote_folder(name), "(MESSAGES UNSEEN)")
            if typ != "OK" or not data or not data[0]:
                continue
            s = data[0].decode(errors="replace")
            msgs = re.search(r"MESSAGES (\d+)", s)
            unseen = re.search(r"UNSEEN (\d+)", s)
            folders.append((name, int(msgs.group(1)) if msgs else 0,
                            int(unseen.group(1)) if unseen else 0, flags))
        folders.sort(key=lambda f: -f[1])
        inbox = next((f for f in folders if f[0].upper() == "INBOX"), ("INBOX", 0, 0, ""))
        trash = next((f for f in folders if f[0] == self.trash_folder), None)
        junk = sum(f[1] for f in folders if "\\junk" in f[3] or f[0].lower() in ("spam", "junk", "bulk", "bulk mail"))
        report("st.loading_dashboard")
        self._select("INBOX")
        age, prev = [], 0
        for label, days in (("age.week", 7), ("age.month", 30), ("age.quarter", 90),
                            ("age.year", 365)):
            n = len(self._search([f"SINCE {_imap_date(days)}"]))
            age.append((label, n - prev, False))
            prev = n
        age.append(("age.older", max(inbox[1] - prev, 0), False))
        return {
            "total": sum(f[1] for f in folders),
            "threads": None,
            "unread": inbox[2],
            "inbox": inbox[1],
            "clutter": trash[1] if trash else junk,
            "clutter_label": "dash.trash" if trash else "dash.spam",
            "sections": [("dash.folders", [(f[0], f[1], f[2], None) for f in folders[:12]])],
            "age": age,
            "age_title": "dash.age_inbox",
        }

    def headers(self, uids, on_progress=None, is_cancelled=None):
        self._ensure()
        self._select("INBOX")
        return self._fetch_headers(uids, on_progress=on_progress, is_cancelled=is_cancelled)

    def find(self, rule_query, protect, on_progress=None, is_cancelled=None):
        crit = translate(rule_query)
        if protect.get("starred", True):
            crit.append("UNFLAGGED")
        days = int(protect.get("older_than_days") or 0)
        if days > 0:
            crit.append(f"BEFORE {_imap_date(days)}")
        uids = self._search(crit)
        if on_progress:
            on_progress(len(uids))
        if not (protect.get("senders") or protect.get("keywords")) or not uids:
            return uids
        hdrs = self._fetch_headers(uids, is_cancelled=is_cancelled)
        return [u for u in uids if u in hdrs and not _protected(hdrs[u], protect)]

    def sample(self, rule_query, protect, n=25):
        uids = self.find(rule_query, protect)
        last = sorted(uids, key=int)[-n:][::-1]
        hdrs = self._fetch_headers(last)
        return [hdrs[u] for u in last if u in hdrs]

    def top_senders(self, scan_count, on_progress=None, is_cancelled=None):
        uids = self._search(["ALL"])
        uids = sorted(uids, key=int)[-scan_count:]
        hdrs = self._fetch_headers(uids, on_progress=on_progress, is_cancelled=is_cancelled)
        counts, names = Counter(), {}
        for h in hdrs.values():
            name, addr = parseaddr(h.get("From", ""))
            addr = addr.lower()
            if not addr:
                continue
            counts[addr] += 1
            if name and addr not in names:
                names[addr] = name
        return [(names.get(a, ""), a, c) for a, c in counts.most_common(60)]

    # ---------- actions ----------
    def _move(self, uidset, dest):
        """Move UIDs from the selected folder; returns COPYUID dest set or None."""
        caps = self.conn.capabilities
        self.conn.untagged_responses.pop("COPYUID", None)
        verb = "MOVE" if "MOVE" in caps else "COPY"
        typ, data = self.conn.uid(verb, uidset, self._quote_folder(dest))
        if typ != "OK":
            raise RuntimeError(f"النقل فشل: {data}")
        dest_set = None
        # COPYUID comes either as a response code we can read back, or inside
        # the tagged OK text ("[COPYUID validity src dst] ...").
        _, cu = self.conn.response("COPYUID")
        texts = [x for x in (cu or []) if x] + [x for x in (data or []) if x]
        for t in texts:
            s = t.decode(errors="replace") if isinstance(t, bytes) else str(t)
            m = re.search(r"(?:COPYUID\s+)?\d+\s+([\d:,]+)\s+([\d:,]+)", s)
            if m:
                dest_set = m.group(2)
                break
        if verb == "COPY":
            self.conn.uid("STORE", uidset, "+FLAGS.SILENT", r"(\Deleted)")
            if "UIDPLUS" in caps:
                self.conn.uid("EXPUNGE", uidset)
            else:
                self.conn.expunge()
        return dest_set

    def _move_safely(self, chunk, dest, ok, failed, dest_sets, src="INBOX"):
        for attempt in range(2):
            try:
                if attempt:
                    self._connect(self._password)
                    self._select(src)
                d = self._move(_compress(chunk), dest)
                if d:
                    dest_sets.append(d)
                ok.extend(chunk)
                return
            except Exception:
                continue
        if len(chunk) > 1:
            for u in chunk:
                self._move_safely([u], dest, ok, failed, dest_sets, src)
        else:
            failed.extend(chunk)

    def trash(self, uids, on_progress=None, is_cancelled=None):
        """Returns (result, undo); result = {"ok": [...], "gone": [], "failed": [...]}.
        UIDs that no longer exist are silently ignored by IMAP servers."""
        self._ensure()
        self._select("INBOX")
        ok, failed, dest_sets, done = [], [], [], 0
        for chunk in _chunks(uids, 300):
            if is_cancelled and is_cancelled():
                break
            self._move_safely(list(chunk), self.trash_folder, ok, failed, dest_sets)
            done += len(chunk)
            if on_progress:
                on_progress(done, len(uids))
        undo = {"kind": "imap", "email": self.email, "trash": self.trash_folder,
                "sets": dest_sets, "count": len(ok)}
        return {"ok": ok, "gone": [], "failed": failed}, undo

    def untrash(self, undo, on_progress=None, is_cancelled=None):
        if not undo.get("sets"):
            raise RuntimeError("السيرفر ده ما بيقولش الرسايل راحت فين، فالتراجع مش متاح. "
                               "تقدر ترجّعها بإيدك من فولدر الـ Trash.")
        self._ensure()
        self._select(undo["trash"])
        total = len(undo["sets"])
        ok, failed, _sets = [], [], []
        for i, s in enumerate(undo["sets"], 1):
            if is_cancelled and is_cancelled():
                break
            try:
                self._move(s, "INBOX")
                ok.append(s)
            except Exception:
                try:
                    self._connect(self._password)
                    self._select(undo["trash"])
                    self._move(s, "INBOX")
                    ok.append(s)
                except Exception:
                    failed.append(s)
            if on_progress:
                on_progress(i, total)
        self._select("INBOX")
        if failed and not ok:
            raise RuntimeError("مقدرتش أرجّع الرسايل. تقدر ترجّعها بإيدك من فولدر الـ Trash.")
        return undo.get("count", 0)
