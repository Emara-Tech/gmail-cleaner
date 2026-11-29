# Inbox Sweep · منظّف الإيميل

Clean thousands of emails in minutes — safely, on your own computer.

**Gmail · Yahoo · iCloud · AOL · Zoho · GMX · Yandex · any IMAP mailbox**

## Features
- **Dashboard**: total emails, unread, Gmail categories (Promotions, Social, Updates…), email age, top senders.
- **Cleaning rules**: ready-made rules plus any Gmail-style search (`from:`, `subject:`, `older_than:`…).
- **Review before cleaning**: a summary of every message that will be moved, with per-message and per-sender opt-out.
- **Protection**: starred messages, chosen senders and subject keywords (invoices, OTPs, bookings…) are never touched.
- **Safe by design**: never deletes permanently. Messages go to Trash, with one-click **Undo**.
- **Scans are reused**: cleaning uses your last scan, and nothing is re-checked until you ask.
- **Private**: no servers. The app talks directly to Google or your mail provider.
- Optional **daily auto-clean** (`InboxSweep.exe --auto` with Windows Task Scheduler).

## Download
Get `InboxSweep-Setup-x.y.z.exe` from the **Releases** page and run it.

> Windows may show "Windows protected your PC" because the app is not code-signed yet.
> Click **More info → Run anyway**.

## Privacy
https://emara-tech.github.io/privacy.html · https://emara-tech.github.io/terms.html

## Building from source
```
pip install -r requirements.txt pyinstaller
build.bat
```
To ship a build where users only click "Sign in", add your Google Cloud **Desktop app** OAuth
client JSON as the repository secret `GOOGLE_CLIENT_JSON`. The workflow embeds it in the exe.

Release: bump `VERSION` in `app/version.py`, then push a tag `vX.Y.Z`. The workflow builds the
installer and publishes a GitHub Release.

---

## بالعربي

**منظّف الإيميل** بينضّف آلاف الرسايل في دقايق، على جهازك ومن غير أي سيرفر.

- **لوحة الإيميل:** عدد الرسايل، والمش مقروء، والتصنيفات، وعمر الرسايل، وأكتر المرسلين.
- **قبل المسح** بتشوف ملخص بكل رسالة، وتقدر تشيل أي رسالة أو مرسل.
- **الفحص بيتحفظ:** المسح بيستخدم آخر فحص، ومفيش فحص تاني غير لما تطلبه.
- **عمره ما بيمسح نهائي:** الرسايل بتروح الـ Trash، وفيه زرار تراجع.
- **الحماية:** الرسايل اللي عليها نجمة، والمرسلين اللي تختارهم، والفواتير، وأكواد التحقق، والحجوزات، كلها مش بتتلمس.
