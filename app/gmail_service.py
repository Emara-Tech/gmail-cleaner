"""Gmail API access: sign-in, search, bulk trash/untrash, top senders."""
import sys
import time
from collections import Counter
from email.utils import parseaddr
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from rules import app_dir

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
RETRIES = 5


class MissingCredentials(Exception):
    pass


def credentials_candidates():
    c = []
    # A public build ships the publisher's Desktop OAuth client inside the exe.
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        c.append(Path(bundle) / "client_secret.json")
    c.append(Path(__file__).resolve().parent / "client_secret.json")
    c.append(app_dir() / "credentials.json")
    if getattr(sys, "frozen", False):
        c.append(Path(sys.executable).parent / "credentials.json")
    c.append(Path(__file__).resolve().parent.parent / "credentials.json")
    c.append(Path.cwd() / "credentials.json")
    return c


def find_credentials_file():
    for c in credentials_candidates():
        if c.exists():
            return c
    return None


def token_path() -> Path:
    return app_dir() / "token.json"


def _chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


class GmailClient:
    kind = "gmail"

    def __init__(self, account=None):
        self.service = None
        self.email = None

    # ---------- shared interface (same as ImapClient) ----------
    def supports(self, rule_query):
        return True

    def find(self, rule_query, protect, on_progress=None, is_cancelled=None):
        from rules import build_query
        return self.list_ids(build_query(rule_query, protect),
                             on_progress=on_progress, is_cancelled=is_cancelled)

    # ---------- auth ----------
    def has_saved_login(self) -> bool:
        return token_path().exists()

    def sign_in(self, interactive=True) -> str:
        creds = None
        tp = token_path()
        if tp.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(tp), SCOPES)
            except Exception:
                creds = None
        if creds and not creds.valid and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None  # refresh token expired/revoked -> sign in again
        if not creds or not creds.valid:
            if not interactive:
                raise RuntimeError("لازم تسجّل دخول من البرنامج الأول.")
            cpath = find_credentials_file()
            if not cpath:
                raise MissingCredentials()
            flow = InstalledAppFlow.from_client_secrets_file(str(cpath), SCOPES)
            creds = flow.run_local_server(
                port=0, open_browser=True,
                success_message="تم تسجيل الدخول. ارجع للبرنامج وتقدر تقفل الصفحة دي.")
        tp.write_text(creds.to_json(), encoding="utf-8")
        self.service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        prof = self.service.users().getProfile(userId="me").execute(num_retries=RETRIES)
        self.email = prof.get("emailAddress")
        return self.email

    def sign_out(self):
        try:
            token_path().unlink()
        except FileNotFoundError:
            pass
        self.service = None
        self.email = None

    # ---------- search ----------
    def list_ids(self, query, on_progress=None, is_cancelled=None, limit=None):
        ids, page = [], None
        users = self.service.users()
        while True:
            resp = users.messages().list(
                userId="me", q=query, maxResults=500, pageToken=page,
                includeSpamTrash=False).execute(num_retries=RETRIES)
            ids.extend(m["id"] for m in resp.get("messages", []))
            if on_progress:
                on_progress(len(ids))
            page = resp.get("nextPageToken")
            if not page or (limit and len(ids) >= limit):
                break
            if is_cancelled and is_cancelled():
                break
        return ids[:limit] if limit else ids

    def get_headers(self, ids, names=("From", "Subject", "Date"),
                    on_progress=None, is_cancelled=None):
        """Fetch selected headers for many messages using batch requests."""
        out = {}

        def cb(request_id, response, exception):
            if exception is None and response:
                hdrs = {h["name"]: h["value"]
                        for h in response.get("payload", {}).get("headers", [])}
                out[response["id"]] = hdrs

        done = 0
        for chunk in _chunks(ids, 40):
            if is_cancelled and is_cancelled():
                break
            batch = self.service.new_batch_http_request(callback=cb)
            for mid in chunk:
                batch.add(self.service.users().messages().get(
                    userId="me", id=mid, format="metadata",
                    metadataHeaders=list(names)))
            batch.execute()
            done += len(chunk)
            if on_progress:
                on_progress(done, len(ids))
            time.sleep(0.25)  # stay under per-user rate limits
        # retry the ones that hit rate limits, one by one
        for mid in [i for i in ids if i not in out][:200]:
            try:
                r = self.service.users().messages().get(
                    userId="me", id=mid, format="metadata",
                    metadataHeaders=list(names)).execute(num_retries=RETRIES)
                out[mid] = {h["name"]: h["value"]
                            for h in r.get("payload", {}).get("headers", [])}
            except HttpError:
                pass
        return out

    # ---------- dashboard ----------
    def _label(self, lid):
        try:
            return self.service.users().labels().get(
                userId="me", id=lid).execute(num_retries=RETRIES)
        except HttpError:
            return {}

    def _count(self, query, cap=20000):
        """Exact count of messages matching query (stops at cap)."""
        n, page = 0, None
        while True:
            r = self.service.users().messages().list(
                userId="me", q=query, maxResults=500, pageToken=page,
                fields="messages/id,nextPageToken").execute(num_retries=RETRIES)
            n += len(r.get("messages", []))
            page = r.get("nextPageToken")
            if not page or n >= cap:
                return n, bool(page)

    def stats(self, report=lambda msg: None):
        prof = self.service.users().getProfile(userId="me").execute(num_retries=RETRIES)
        report("st.loading_dashboard")
        lab = {k: self._label(k) for k in (
            "INBOX", "UNREAD", "STARRED", "IMPORTANT", "SENT", "SPAM", "TRASH",
            "CATEGORY_PERSONAL", "CATEGORY_PROMOTIONS", "CATEGORY_SOCIAL",
            "CATEGORY_UPDATES", "CATEGORY_FORUMS")}
        t = lambda k: lab[k].get("messagesTotal", 0)  # noqa: E731
        u = lambda k: lab[k].get("messagesUnread", 0)  # noqa: E731
        categories = [
            ("cat.primary", t("CATEGORY_PERSONAL"), u("CATEGORY_PERSONAL"), None),
            ("cat.promotions", t("CATEGORY_PROMOTIONS"), u("CATEGORY_PROMOTIONS"),
             "category:promotions"),
            ("cat.social", t("CATEGORY_SOCIAL"), u("CATEGORY_SOCIAL"), "category:social"),
            ("cat.updates", t("CATEGORY_UPDATES"), u("CATEGORY_UPDATES"),
             "category:updates"),
            ("cat.forums", t("CATEGORY_FORUMS"), u("CATEGORY_FORUMS"), "category:forums"),
        ]
        status = [
            ("status.inbox", t("INBOX"), u("INBOX"), None),
            ("status.starred", t("STARRED"), u("STARRED"), None),
            ("status.important", t("IMPORTANT"), u("IMPORTANT"), None),
            ("status.sent", t("SENT"), 0, None),
            ("status.spam", t("SPAM"), u("SPAM"), None),
            ("status.trash", t("TRASH"), 0, None),
        ]
        report("st.loading_dashboard")
        age = []
        prev = 0
        for label, q in (("age.week", "newer_than:7d"), ("age.month", "newer_than:30d"),
                         ("age.quarter", "newer_than:90d"), ("age.year", "newer_than:365d")):
            n, more = self._count(q + " -in:sent -in:chats")
            age.append((label, n - prev, more))
            prev = n
        total_rx = max(prof.get("messagesTotal", 0) - t("SENT") - t("SPAM") - t("TRASH"), 0)
        age.append(("age.older", max(total_rx - prev, 0), False))
        return {
            "total": prof.get("messagesTotal", 0),
            "threads": prof.get("threadsTotal", 0),
            "unread": u("INBOX"),
            "inbox": t("INBOX"),
            "clutter": t("CATEGORY_PROMOTIONS") + t("CATEGORY_SOCIAL"),
            "clutter_label": "dash.clutter",
            "sections": [("dash.categories", categories), ("dash.status", status)],
            "age": age,
            "age_title": "dash.age_all",
        }

    def headers(self, ids, on_progress=None, is_cancelled=None):
        return self.get_headers(ids, on_progress=on_progress, is_cancelled=is_cancelled)

    def sample(self, rule_query, protect, n=20):
        from rules import build_query
        ids = self.list_ids(build_query(rule_query, protect), limit=n)
        hdrs = self.get_headers(ids)
        return [hdrs[i] for i in ids if i in hdrs]

    def top_senders(self, scan_count, query="-in:sent -in:drafts",
                    on_progress=None, is_cancelled=None):
        ids = self.list_ids(query, limit=scan_count, is_cancelled=is_cancelled)
        hdrs = self.get_headers(ids, names=("From",), on_progress=on_progress,
                                is_cancelled=is_cancelled)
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

    # ---------- actions (never raise for single bad messages) ----------
    def _modify_one(self, mid, add, remove):
        """Returns True if done, None if the message no longer exists, False on error."""
        users = self.service.users().messages()
        for attempt in range(3):
            try:
                if add == ["TRASH"] and not remove:
                    users.trash(userId="me", id=mid).execute(num_retries=RETRIES)
                elif remove == ["TRASH"] and not add:
                    users.untrash(userId="me", id=mid).execute(num_retries=RETRIES)
                else:
                    body = {"addLabelIds": add or [], "removeLabelIds": remove or []}
                    users.modify(userId="me", id=mid, body=body).execute(num_retries=RETRIES)
                return True
            except HttpError as e:
                if getattr(e.resp, "status", 0) in (400, 404):
                    return None  # deleted already / invalid id -> nothing to do
                time.sleep(2 * (attempt + 1))
            except Exception:  # network hiccup
                time.sleep(2 * (attempt + 1))
        return False

    def _modify_chunk(self, chunk, add, remove, ok, gone, failed):
        body = {"ids": chunk}
        if add:
            body["addLabelIds"] = add
        if remove:
            body["removeLabelIds"] = remove
        for attempt in range(3):
            try:
                self.service.users().messages().batchModify(
                    userId="me", body=body).execute(num_retries=RETRIES)
                ok.extend(chunk)
                return
            except HttpError as e:
                if getattr(e.resp, "status", 0) in (400, 404):
                    break  # some id is bad -> split
                time.sleep(3 * (attempt + 1))
            except Exception:
                time.sleep(3 * (attempt + 1))
        if len(chunk) > 50:
            half = len(chunk) // 2
            self._modify_chunk(chunk[:half], add, remove, ok, gone, failed)
            self._modify_chunk(chunk[half:], add, remove, ok, gone, failed)
            return
        for mid in chunk:
            r = self._modify_one(mid, add, remove)
            (ok if r else gone if r is None else failed).append(mid)

    def _modify_all(self, ids, add=None, remove=None, on_progress=None, is_cancelled=None):
        ok, gone, failed = [], [], []
        done = 0
        for chunk in _chunks(ids, 500):
            if is_cancelled and is_cancelled():
                break
            self._modify_chunk(list(chunk), add, remove, ok, gone, failed)
            done += len(chunk)
            if on_progress:
                on_progress(done, len(ids))
        return ok, gone, failed

    def trash(self, ids, on_progress=None, is_cancelled=None):
        """Move messages to Trash (recoverable for 30 days).
        Returns (result, undo); result = {"ok": [...], "gone": [...], "failed": [...]}."""
        ok, gone, failed = self._modify_all(ids, add=["TRASH"], on_progress=on_progress,
                                            is_cancelled=is_cancelled)
        undo = {"kind": "gmail", "email": self.email, "ids": ok, "count": len(ok)}
        return {"ok": ok, "gone": gone, "failed": failed}, undo

    def untrash(self, undo, on_progress=None, is_cancelled=None):
        ids = undo["ids"] if isinstance(undo, dict) else undo  # old format: plain list
        ok, gone, failed = self._modify_all(ids, remove=["TRASH"], on_progress=on_progress,
                                            is_cancelled=is_cancelled)
        return len(ok)


def friendly_error(e: Exception) -> str:
    try:
        from ui.i18n import language
        en = language() == "en"
    except Exception:
        en = False

    def t(ar, en_text):
        return en_text if en else ar

    if isinstance(e, MissingCredentials):
        return t("ملف الربط بجوجل مش موجود.", "The Google connection file is missing.")
    if isinstance(e, HttpError):
        status = getattr(e.resp, "status", "?")
        if status == 403:
            return t("جوجل رفض الطلب (403). لو البرنامج لسه في وضع التجربة، لازم إيميلك يكون متضاف كمستخدم تجريبي.",
                     "Google refused the request (403). While the app is in testing, your address must be added as a test user.")
        if status == 429:
            return t("جوجل طلب نهدّى شوية (429). استنى دقيقة وجرّب تاني.",
                     "Google asked us to slow down (429). Wait a minute and try again.")
        return t(f"خطأ من جوجل ({status}).", f"Google returned an error ({status}).")
    msg = str(e) or e.__class__.__name__
    if "invalid_grant" in msg:
        return t("تسجيل الدخول انتهى. اعمل تسجيل خروج وادخل تاني.", "Your sign-in expired. Sign out and sign in again.")
    if isinstance(e, (TimeoutError, ConnectionError, OSError)) and not isinstance(e, FileNotFoundError):
        return t("مفيش اتصال بالسيرفر. اتأكد من النت وجرّب تاني.", "Couldn't reach the server. Check your connection and try again.")
    return msg
