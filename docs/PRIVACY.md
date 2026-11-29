# Privacy Policy — Inbox Sweep (منظّف الإيميل)

_Last updated: 29 November 2026_

Inbox Sweep is a Windows desktop application published by **Emara Tech** that helps you review and bulk-clean your own mailbox.

## Summary
- Inbox Sweep runs **entirely on your computer**. There is no Inbox Sweep server.
- Your email data is **never sent to us or to anyone else**. The app talks directly to Google (Gmail API) or to your own email provider (IMAP).
- The app **never permanently deletes** email. It only moves messages you approve to your Trash.

## What data the app accesses
When you sign in, you grant Inbox Sweep access to your mailbox. The app reads:
- Message metadata: sender, subject, date, labels/folders, read/unread and starred status.
- Message counts per label or folder (for the dashboard).

The app does **not** read message bodies or attachments, and does not send email.

## How the data is used
Only to show you statistics about your mailbox, list the messages that match the cleaning rules you choose, and move the messages you approve to Trash (or restore them with Undo).

## What is stored, and where
Everything is stored locally on your computer, in `%APPDATA%\GmailCleaner`:
- Your settings (rules and protections).
- A sign-in token for Gmail (`token.json`). IMAP passwords are stored in Windows Credential Manager.
- A local activity log, the last dashboard numbers, and the IDs of the last cleanup (for Undo).
- Optional Excel reports you choose to save, in `Documents\GmailCleaner Reports`.

Nothing is uploaded, sold, shared, or used for advertising or AI training.

## Google API Services User Data Policy
Inbox Sweep's use and transfer of information received from Google APIs will adhere to the
[Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy),
including the Limited Use requirements.

## Deleting your data / revoking access
- **Sign out** in the app deletes the local sign-in token (and the saved IMAP password).
- You can revoke access at any time from https://myaccount.google.com/permissions.
- Uninstalling the app and deleting `%APPDATA%\GmailCleaner` removes all local data.

## Contact
mohamed_2010em@yahoo.com

---

# سياسة الخصوصية — منظّف الإيميل

- البرنامج بيشتغل **على جهازك بس**، ومفيش أي سيرفر بتاعنا.
- بيانات إيميلك **مش بتتبعت لينا ولا لأي حد**. البرنامج بيكلّم جوجل أو سيرفر إيميلك مباشرة.
- البرنامج بيقرا بس: المرسل، والموضوع، والتاريخ، والتصنيف، وحالة الرسالة. **مش بيقرا محتوى الرسايل ولا المرفقات، ومش بيبعت إيميلات.**
- **عمره ما بيمسح نهائي.** الرسايل اللي إنت توافق عليها بس بتتنقل للـ Trash.
- كل الإعدادات وبيانات الدخول محفوظة على جهازك في `%APPDATA%\GmailCleaner`.
- تقدر تلغي صلاحية البرنامج في أي وقت من https://myaccount.google.com/permissions.
- استخدام البرنامج لبيانات Google API ملتزم بـ Google API Services User Data Policy، ومن ضمنها شروط Limited Use.
