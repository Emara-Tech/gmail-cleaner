"""Cleaning rules, protections and settings storage."""
import json
import os
import uuid
from pathlib import Path


def app_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    p = Path(base) / "GmailCleaner"
    p.mkdir(parents=True, exist_ok=True)
    return p


DEFAULT_RULES = [
    {"id": "promotions", "name": "الإعلانات (Promotions)",
     "query": "category:promotions", "enabled": True},
    {"id": "social", "name": "لينكدإن والسوشيال (Social)",
     "query": "category:social", "enabled": True},
    {"id": "jobs", "name": "تنبيهات الوظايف (Indeed / LinkedIn / Naukri)",
     "query": "from:(jobalert.indeed.com OR match.indeed.com OR "
              "jobalerts-noreply@linkedin.com OR jobs-noreply@linkedin.com OR "
              "naukrigulf.com)",
     "enabled": False},
    {"id": "forums", "name": "المنتديات والجروبات (Forums)",
     "query": "category:forums", "enabled": False},
    {"id": "updates", "name": "التحديثات (Updates) — خلي بالك فيها فواتير",
     "query": "category:updates", "enabled": False},
]

DEFAULT_PROTECT = {
    "starred": True,
    "important": False,
    "older_than_days": 0,
    "senders": [],
    "keywords": [
        "invoice", "receipt", "statement", "OTP",
        "verification", "password", "flight", "booking", "ticket", "application",
        "فاتورة", "إيصال", "كشف حساب", "رمز التحقق", "كلمة المرور",
        "حجز", "تذكرة", "رحلة",
    ],
}


def _or_group(op: str, values):
    """Build a Gmail OR group like {from:a from:b}. Braces mean OR in Gmail."""
    vals = [v.strip() for v in values if v and v.strip()]
    if not vals:
        return ""
    items = []
    for v in vals:
        if " " in v or '"' in v:
            v = '"' + v.replace('"', "") + '"'
        items.append(f"{op}:{v}")
    return "{" + " ".join(items) + "}"


def build_query(rule_query: str, protect: dict) -> str:
    parts = [f"({rule_query.strip()})", "-in:sent", "-in:drafts", "-in:chats"]
    if protect.get("starred", True):
        parts.append("-is:starred")
    if protect.get("important", False):
        parts.append("-is:important")
    days = int(protect.get("older_than_days") or 0)
    if days > 0:
        parts.append(f"older_than:{days}d")
    senders = _or_group("from", protect.get("senders", []))
    if senders:
        parts.append("-" + senders)
    keywords = _or_group("subject", protect.get("keywords", []))
    if keywords:
        parts.append("-" + keywords)
    return " ".join(parts)


DEFAULT_NAMES = {r["id"]: r["name"] for r in DEFAULT_RULES}


def rule_title(rule, tr=None):
    """Built-in rules show their translated name until the user renames them."""
    if tr and DEFAULT_NAMES.get(rule.get("id")) == rule.get("name"):
        return tr("rule." + rule["id"])
    return rule.get("name", "")


def new_rule(name: str, query: str) -> dict:
    return {"id": uuid.uuid4().hex[:8], "name": name, "query": query, "enabled": True}


class Settings:
    def __init__(self):
        self.path = app_dir() / "settings.json"
        self.rules = [dict(r) for r in DEFAULT_RULES]
        self.protect = json.loads(json.dumps(DEFAULT_PROTECT))
        # {"type": "gmail"} or {"type": "imap", "provider", "email", "host", "port"}
        self.account = {"type": "gmail"}
        self.ui = {"theme": "system", "lang": "ar", "reduce_motion": False, "clean_view": "cards"}
        self.load()

    def load(self):
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.rules = data.get("rules") or self.rules
            p = data.get("protect") or {}
            self.protect.update(p)
            self.account = data.get("account") or self.account
            self.ui.update(data.get("ui") or {})
        except Exception:
            pass  # corrupt settings -> keep defaults

    def save(self):
        self.path.write_text(
            json.dumps({"rules": self.rules, "protect": self.protect,
                        "account": self.account, "ui": self.ui},
                       ensure_ascii=False, indent=2),
            encoding="utf-8")


def last_run_path() -> Path:
    return app_dir() / "last_run.json"


def log_path() -> Path:
    return app_dir() / "log.txt"


def append_log(line: str):
    from datetime import datetime
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(log_path(), "a", encoding="utf-8") as f:
        f.write(f"[{stamp}] {line}\n")
