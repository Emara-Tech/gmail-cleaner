"""Arabic / English strings. tr(key, **kw) returns the string for the current language."""

_LANG = "ar"

S = {
    # app / navigation
    "app.name": ("منظّف الإيميل", "Inbox Sweep"),
    "app.other": ("Inbox Sweep", "منظّف الإيميل"),
    "nav.dashboard": ("لوحة الإيميل", "Dashboard"),
    "nav.clean": ("مركز التنضيف", "Cleaning center"),
    "nav.senders": ("المرسلين", "Senders"),
    "nav.protect": ("الحماية", "Protection"),
    "nav.history": ("السجل", "Activity"),
    "nav.settings": ("الإعدادات", "Settings"),
    "ver": ("الإصدار {v}", "Version {v}"),

    # generic
    "ok": ("تمام", "OK"), "cancel": ("إلغاء", "Cancel"), "close": ("قفل", "Close"),
    "save": ("حفظ", "Save"), "delete": ("حذف", "Delete"), "edit": ("تعديل", "Edit"),
    "yes": ("أيوه", "Yes"), "back": ("رجوع", "Back"), "err.title": ("خطأ", "Error"),
    "done.title": ("خلصنا", "Done"),

    # account / header
    "acct.signed_out": ("مش مسجّل دخول", "Not signed in"),
    "acct.sign_in": ("تسجيل الدخول", "Sign in"),
    "acct.sign_out": ("تسجيل خروج", "Sign out"),
    "acct.dlg_title": ("اختار الإيميل", "Choose your mailbox"),
    "acct.dlg_sub": ("البرنامج بيكلّم خدمة الإيميل مباشرة من جهازك، ومفيش أي سيرفر في النص.",
                     "The app talks to your provider directly from this PC — no servers in between."),
    "acct.gmail_desc": ("دخول آمن بحساب جوجل", "Secure Google sign-in"),
    "acct.imap_desc": ("بـ App Password", "With an app password"),
    "acct.other": ("إيميل شغل / سيرفر تاني", "Work or other server"),
    "acct.outlook_desc": ("مش مدعوم لسه", "Not supported yet"),
    "acct.outlook_note": ("مايكروسوفت قفلت الدخول بالباسورد على Outlook وHotmail، والدعم ده لسه مش موجود.",
                          "Microsoft turned off password sign-in for Outlook/Hotmail; support is not available yet."),
    "acct.gmail_note": ("هيفتح المتصفح وتوافق على الدخول بحساب جوجل.",
                        "Your browser will open so you can approve Google sign-in."),
    "acct.email": ("الإيميل", "Email"), "acct.password": ("App Password", "App password"),
    "acct.server": ("سيرفر IMAP", "IMAP server"), "acct.port": ("Port", "Port"),
    "acct.remember": ("افتكر الباسورد (بيتحفظ مشفّر في ويندوز)",
                      "Remember password (encrypted in Windows Credential Manager)"),
    "acct.how": ("مش الباسورد العادي — اعمل App Password من:", "Not your normal password — create an app password at:"),
    "acct.need_2fa": ("لازم التحقق بخطوتين يكون متفعّل.", "Two-step verification must be turned on."),
    "acct.continue": ("متابعة", "Continue"),
    "acct.missing": ("اكتب الإيميل والـ App Password وسيرفر IMAP.", "Enter the email, app password and IMAP server."),

    # status bar
    "st.ready": ("جاهز", "Ready"), "st.stop": ("إيقاف", "Stop"),
    "st.stopping": ("بيوقف بعد الدفعة الحالية...", "Stopping after the current batch…"),
    "st.error": ("حصل خطأ", "Something went wrong"),
    "st.signing_in_browser": ("وافق على الدخول في المتصفح...", "Approve the sign-in in your browser…"),
    "st.signing_in": ("بيسجّل الدخول...", "Signing in…"),
    "st.signed_in": ("تم تسجيل الدخول", "Signed in"),
    "st.loading_dashboard": ("بيجهّز اللوحة...", "Loading dashboard…"),
    "st.dashboard_updated": ("اللوحة اتحدّثت", "Dashboard updated"),
    "st.scanning": ("بيفحص: {name} ({n})", "Scanning: {name} ({n})"),
    "st.scan_done": ("الفحص خلص: {n} رسالة", "Scan complete: {n} emails"),
    "st.preparing": ("بيجهّز الملخص...", "Preparing the summary…"),
    "st.trashing": ("بينقل للـ Trash...", "Moving to Trash…"),
    "st.restoring": ("بيرجّع الرسايل...", "Restoring emails…"),
    "st.senders_scan": ("بيحلل المرسلين...", "Analysing senders…"),
    "st.sample": ("بيجيب عينة...", "Loading sample…"),
    "st.cancelled": ("اتلغى", "Cancelled"),
    "st.nothing_moved": ("ماتمسحش حاجة", "Nothing was moved"),

    # toasts
    "toast.signed_in": ("دخلت بـ {email}", "Signed in as {email}"),
    "toast.signed_out": ("خرجت من الحساب", "Signed out"),
    "toast.cleaned": ("اتنقل {n} رسالة للـ Trash", "Moved {n} emails to Trash"),
    "toast.cleaned_gone": ("{n} كانت اتمسحت قبل كده", "{n} were already gone"),
    "toast.failed_some": ("{n} رسالة ما اتنقلتش — جرّب تاني بعدين", "{n} emails couldn't be moved — try again later"),
    "toast.restored": ("رجع {n} رسالة", "Restored {n} emails"),
    "toast.saved": ("اتحفظ", "Saved"),
    "toast.scan_reset": ("الحماية اتغيرت، فنتايج الفحص القديمة اتلغت", "Protection changed — previous scan results were cleared"),
    "toast.rule_added": ("اتضافت القاعدة", "Rule added"),
    "toast.rule_deleted": ("اتحذفت القاعدة", "Rule deleted"),
    "toast.protected_added": ("اتضاف {n} للحماية", "Added {n} to protection"),
    "toast.nothing": ("مفيش رسايل تتنضّف", "Nothing to clean"),
    "toast.select_rule": ("فعّل قاعدة واحدة على الأقل", "Turn on at least one rule"),
    "toast.login_first": ("سجّل دخول الأول", "Sign in first"),
    "toast.select_senders": ("اختار مرسل واحد على الأقل", "Select at least one sender"),
    "toast.unsupported": ("القاعدة دي بتشتغل على جيميل بس", "This rule only works with Gmail"),

    # dashboard
    "dash.subtitle": ("نظرة سريعة على إيميلك", "An overview of your mailbox"),
    "dash.refresh": ("تحديث الأرقام", "Refresh"),
    "dash.updated": ("آخر تحديث {t}", "Updated {t}"),
    "dash.empty_title": ("لسه مفيش أرقام", "No numbers yet"),
    "dash.empty_body": ("سجّل دخول ودوس «تحديث الأرقام» عشان تشوف إجمالي إيميلك وتصنيفه.",
                        "Sign in and press Refresh to see your mailbox at a glance."),
    "dash.total": ("إجمالي الرسايل", "Total emails"),
    "dash.threads": ("{n} محادثة", "{n} conversations"),
    "dash.inbox": ("في الوارد", "In inbox"),
    "dash.unread": ("غير مقروء", "Unread"),
    "dash.unread_pct": ("{p}% من الوارد", "{p}% of inbox"),
    "dash.clutter": ("إعلانات + سوشيال", "Promotions + Social"),
    "dash.clutter_pct": ("{p}% من الإجمالي", "{p}% of all email"),
    "dash.trash": ("في الـ Trash", "In Trash"),
    "dash.spam": ("سبام", "Spam"),
    "dash.categories": ("التصنيف", "Categories"),
    "dash.folders": ("الفولدرات", "Folders"),
    "dash.status": ("الحالة", "Status"),
    "dash.age_all": ("عمر الرسايل", "Email age"),
    "dash.age_inbox": ("عمر رسايل الوارد", "Inbox age"),
    "dash.top_senders": ("أكتر المرسلين", "Top senders"),
    "dash.top_hint": ("من آخر 500 رسالة", "from the latest 500 emails"),
    "dash.clean": ("نضّف", "Clean"),
    "dash.unread_legend": ("غير مقروء", "unread"),
    "dash.clutter_legend": ("إعلانات وسوشيال", "promotions & social"),
    "cat.primary": ("الأساسي", "Primary"),
    "cat.promotions": ("الإعلانات", "Promotions"),
    "cat.social": ("السوشيال", "Social"),
    "cat.updates": ("التحديثات", "Updates"),
    "cat.forums": ("المنتديات", "Forums"),
    "status.inbox": ("الوارد", "Inbox"),
    "status.starred": ("عليها نجمة", "Starred"),
    "status.important": ("مهمة", "Important"),
    "status.sent": ("المرسَل", "Sent"),
    "status.spam": ("السبام", "Spam"),
    "status.trash": ("الـ Trash", "Trash"),
    "age.week": ("آخر أسبوع", "Last 7 days"),
    "age.month": ("آخر شهر", "Last 30 days"),
    "age.quarter": ("آخر 3 شهور", "Last 3 months"),
    "age.year": ("آخر سنة", "Last year"),
    "age.older": ("أقدم من سنة", "Older than a year"),

    # cleaning center
    "clean.subtitle": ("فعّل القواعد، افحص، راجع، ونضّف. كل حاجة بتروح الـ Trash وتقدر ترجّعها.",
                       "Turn on rules, scan, review, clean. Everything goes to Trash and can be restored."),
    "clean.sum_active": ("قواعد مفعّلة", "Active rules"),
    "clean.sum_active_sub": ("من {n}", "of {n}"),
    "clean.sum_matching": ("رسايل هتتنضّف", "Emails to clean"),
    "clean.sum_matching_sub": ("من غير تكرار", "unique — no duplicates"),
    "clean.sum_last": ("آخر فحص", "Last scan"),
    "clean.never": ("لسه", "Never"),
    "clean.needs_scan": ("فيه قواعد محتاجة فحص", "Some rules need a scan"),
    "clean.cached": ("بيتستخدم في المسح لحد ما تفحص تاني", "Reused for cleaning until you rescan"),
    "clean.search": ("دوّر في القواعد...", "Search rules…"),
    "clean.f_all": ("الكل", "All"), "clean.f_on": ("المفعّلة", "Active"),
    "clean.f_off": ("المتوقفة", "Off"), "clean.f_unsupported": ("مش مدعومة", "Unsupported"),
    "clean.sort_name": ("ترتيب بالاسم", "Sort by name"), "clean.sort_count": ("ترتيب بالعدد", "Sort by matches"),
    "clean.view_cards": ("كروت", "Cards"), "clean.view_table": ("جدول", "Table"),
    "clean.add_rule": ("قاعدة جديدة", "New rule"),
    "clean.not_scanned": ("لسه ما اتفحصتش", "Not scanned"),
    "clean.matches": ("{n} رسالة", "{n} emails"),
    "clean.gmail_only": ("جيميل بس", "Gmail only"),
    "clean.unsupported_tip": ("القاعدة دي بتشتغل على جيميل بس، وهتتخطّى في الإيميل ده.",
                              "This rule only works with Gmail and is skipped for this mailbox."),
    "clean.preview": ("معاينة", "Preview"),
    "clean.scan": ("افحص", "Scan"),
    "clean.rescan": ("إعادة الفحص", "Rescan"),
    "clean.review": ("راجع ونضّف", "Review & clean"),
    "clean.summary_only": ("ملخص بس", "Summary only"),
    "clean.undo": ("تراجع عن آخر تنضيف", "Undo last cleanup"),
    "clean.next": ("قبل أي نقل للـ Trash هتشوف كل رسالة وتقدر تشيل اللي مش عايزه.",
                   "Before anything moves to Trash you'll see every email and can exclude any."),
    "clean.preview_title": ("معاينة القاعدة", "Rule preview"),
    "clean.preview_empty": ("اختار قاعدة عشان تشوف عينة من الرسايل اللي هتتنضّف.",
                            "Select a rule to preview emails it would clean."),
    "clean.preview_count": ("أحدث {n} رسالة مطابقة", "Latest {n} matching emails"),
    "clean.preview_none": ("مفيش رسايل مطابقة", "No matching emails"),
    "clean.empty_search": ("مفيش قواعد مطابقة", "No matching rules"),
    "clean.col_on": ("مفعّلة", "On"), "clean.col_rule": ("القاعدة", "Rule"),
    "clean.col_query": ("البحث", "Query"), "clean.col_count": ("العدد", "Matches"),
    "clean.delete_title": ("حذف القاعدة", "Delete rule"),
    "clean.delete_body": ("هتتحذف قاعدة «{name}». الرسايل نفسها مش هتتأثر.",
                          "The rule “{name}” will be deleted. Your emails are not affected."),
    "rule.promotions": ("الإعلانات", "Promotions"),
    "rule.social": ("لينكدإن والسوشيال", "Social & LinkedIn"),
    "rule.jobs": ("تنبيهات الوظايف", "Job alerts"),
    "rule.forums": ("المنتديات والجروبات", "Forums & groups"),
    "rule.updates": ("التحديثات (فيها فواتير — خلي بالك)", "Updates (may include receipts)"),
    "rule.dlg_title": ("قاعدة تنضيف", "Cleaning rule"),
    "rule.name": ("الاسم", "Name"),
    "rule.query": ("بحث", "Search query"),
    "rule.hint": ("أي بحث بتكتبه في جيميل ينفع هنا. أمثلة: from:noon.com  ·  subject:newsletter  ·  older_than:30d",
                  "Any Gmail search works. Examples: from:noon.com · subject:newsletter · older_than:30d"),

    # review dialog
    "review.title": ("راجع قبل التنضيف", "Review before cleaning"),
    "review.will_move": ("هيتنقل {n} رسالة للـ Trash", "{n} emails will move to Trash"),
    "review.summary_title": ("{n} رسالة مطابقة", "{n} matching emails"),
    "review.excluded": ("شلت {n}", "{n} excluded"),
    "review.safe": ("مفيش أي حاجة بتتمسح نهائي — زرار التراجع بيرجّع كله.",
                    "Nothing is deleted permanently — Undo restores everything."),
    "review.tab_summary": ("الملخص", "Summary"),
    "review.tab_messages": ("كل الرسايل ({n})", "All emails ({n})"),
    "review.by_rule": ("حسب القاعدة", "By rule"),
    "review.senders": ("المرسلين — شيل العلامة عشان تحمي كل رسايل المرسل",
                       "Senders — untick to keep all of a sender's emails"),
    "review.search": ("دوّر في المرسل أو الموضوع...", "Search sender or subject…"),
    "review.all": ("علّم الكل", "Select all"), "review.none": ("شيل الكل", "Clear all"),
    "review.col_date": ("التاريخ", "Date"), "review.col_sender": ("المرسل", "Sender"),
    "review.col_subject": ("الموضوع", "Subject"), "review.col_rule": ("القاعدة", "Rule"),
    "review.col_email": ("الإيميل", "Email"), "review.col_count": ("العدد", "Count"),
    "review.excel": ("حفظ Excel", "Export to Excel"),
    "review.move": ("انقل {n} للـ Trash", "Move {n} to Trash"),
    "review.range": ("من {a} لحد {b}", "From {a} to {b}"),

    # senders
    "senders.subtitle": ("اعرف مين بيبعتلك أكتر، ونضّف أو احمي بضغطة.", "See who emails you most — clean or protect in one click."),
    "senders.scan_last": ("حلّل آخر", "Analyse the latest"),
    "senders.messages": ("رسالة", "emails"),
    "senders.scan": ("حلّل", "Analyse"),
    "senders.search": ("دوّر على مرسل...", "Search senders…"),
    "senders.make_rule": ("اعملهم قاعدة", "Create rule"),
    "senders.protect": ("احميهم", "Protect"),
    "senders.clean": ("راجع ونضّف", "Review & clean"),
    "senders.selected": ("{n} مختار", "{n} selected"),
    "senders.empty_title": ("لسه ما حللتش المرسلين", "No senders analysed yet"),
    "senders.empty_body": ("دوس «حلّل» عشان تشوف أكتر الناس والشركات اللي بتبعتلك.",
                           "Press Analyse to see who sends you the most email."),
    "senders.rule_name": ("{n} مرسلين", "{n} senders"),

    # protection
    "protect.subtitle": ("الحاجات دي عمرها ما هتتنضّف، مهما كانت القواعد.", "These are never cleaned, whatever the rules say."),
    "protect.general": ("قواعد عامة", "General"),
    "protect.starred": ("الرسايل اللي عليها نجمة", "Starred emails"),
    "protect.starred_d": ("ما تتلمسش أبدًا", "Never touched"),
    "protect.important": ("الرسايل المهمة (Important)", "Emails marked Important"),
    "protect.important_d": ("جيميل بس", "Gmail only"),
    "protect.older": ("نضّف بس الرسايل الأقدم من", "Only clean emails older than"),
    "protect.days": ("يوم", "days"),
    "protect.any": ("صفر = أي تاريخ", "0 = any date"),
    "protect.senders": ("مرسلين محميين", "Protected senders"),
    "protect.senders_h": ("إيميل أو دومين، مثال: mybank.com", "Email or domain, e.g. mybank.com"),
    "protect.keywords": ("كلمات بتحمي الرسالة", "Protected keywords"),
    "protect.keywords_h": ("لو الكلمة موجودة في الموضوع، الرسالة مش هتتنضّف", "Emails whose subject contains these are never cleaned"),
    "protect.add": ("إضافة", "Add"),
    "protect.add_sender": ("ضيف إيميل أو دومين", "Add an email or domain"),
    "protect.add_kw": ("ضيف كلمة", "Add a keyword"),
    "protect.save": ("حفظ الحماية", "Save protection"),
    "protect.unsaved": ("فيه تعديلات ما اتحفظتش", "Unsaved changes"),

    # history
    "history.subtitle": ("كل فحص وتنضيف وتراجع بيتسجل هنا على جهازك بس.", "Every scan, cleanup and undo — stored only on this PC."),
    "history.search": ("دوّر في السجل...", "Search activity…"),
    "history.f_all": ("الكل", "All"), "history.f_clean": ("تنضيف", "Cleanups"),
    "history.f_scan": ("فحص", "Scans"), "history.f_undo": ("تراجع", "Undo"),
    "history.f_error": ("أخطاء", "Errors"),
    "history.empty_title": ("مفيش نشاط لسه", "No activity yet"),
    "history.empty_body": ("أول ما تفحص أو تنضّف هتلاقي كل حاجة متسجلة هنا.", "Scans and cleanups will appear here."),

    # settings / about
    "settings.subtitle": ("المظهر واللغة والحساب ومعلومات البرنامج.", "Appearance, language, account and app info."),
    "settings.appearance": ("المظهر", "Appearance"),
    "settings.theme": ("الوضع", "Theme"),
    "settings.theme_system": ("النظام", "System"),
    "settings.theme_light": ("فاتح", "Light"),
    "settings.theme_dark": ("داكن", "Dark"),
    "settings.language": ("اللغة", "Language"),
    "settings.motion": ("قلّل الحركة", "Reduce motion"),
    "settings.motion_d": ("بيوقف الأنيميشن والانتقالات", "Turns off animations and transitions"),
    "settings.account": ("الحساب", "Account"),
    "settings.data": ("البيانات", "Data"),
    "settings.data_d": ("الإعدادات وبيانات الدخول والسجل محفوظين على جهازك بس.",
                        "Settings, sign-in data and history are stored only on this PC."),
    "settings.open_folder": ("فتح فولدر البيانات", "Open data folder"),
    "settings.about": ("عن البرنامج", "About"),
    "settings.privacy": ("سياسة الخصوصية", "Privacy policy"),
    "settings.website": ("الموقع", "Website"),
    "about.local": ("كل حاجة على جهازك", "Everything stays on your PC"),
    "about.local_d": ("البرنامج بيكلّم جوجل أو سيرفر إيميلك مباشرة. مفيش سيرفر وسيط، ومفيش بيانات بتتبعت لحد.",
                      "The app talks directly to Google or your mail server. No servers in between, nothing is shared."),
    "about.trash": ("عمره ما بيمسح نهائي", "Never deletes permanently"),
    "about.trash_d": ("الرسايل بتروح الـ Trash، وزرار التراجع بيرجّعها.", "Emails go to Trash and Undo brings them back."),
    "about.review": ("بتراجع قبل أي تنضيف", "You review before anything moves"),
    "about.review_d": ("بتشوف كل رسالة وتقدر تشيل اللي مش عايزه.", "See every email and exclude what you want."),
    "about.keys": ("بيانات الدخول محمية", "Sign-in data is protected"),
    "about.keys_d": ("محفوظة على جهازك، والباسوردات في Windows Credential Manager.",
                     "Stored on this PC; passwords in Windows Credential Manager."),

    # dialogs
    "undo.title": ("تراجع", "Undo"),
    "undo.none": ("مفيش تنضيف سابق أرجّعه.", "There is no cleanup to undo."),
    "undo.other": ("آخر تنضيف كان على إيميل تاني ({e}). ادخل بيه الأول.",
                   "The last cleanup was on another mailbox ({e}). Sign in to it first."),
    "undo.confirm": ("هرجّع {n} رسالة من الـ Trash لمكانها.", "{n} emails will be restored from Trash."),
    "undo.do": ("رجّعهم", "Restore"),
    "cred.title": ("ملف الربط بجوجل", "Google connection file"),
    "cred.body": ("النسخة دي محتاجة ملف ربط من Google Cloud (client_secret_....json). اختاره من الشاشة الجاية.",
                  "This build needs a Google Cloud client file (client_secret_….json). Choose it next."),
    "cred.bad": ("الملف ده مش ملف Desktop app من Google Cloud.", "That file isn't a Google Cloud Desktop-app client."),
}


def set_language(lang):
    global _LANG
    _LANG = "en" if lang == "en" else "ar"


def language():
    return _LANG


def is_rtl():
    return _LANG == "ar"


def has(key):
    return key in S


def tr(key, **kw):
    pair = S.get(key)
    if pair is None:
        text = key
    else:
        text = pair[1] if _LANG == "en" else pair[0]
    if kw:
        kw = {k: (f"{v:,}" if isinstance(v, int) else v) for k, v in kw.items()}
        try:
            text = text.format(**kw)
        except (KeyError, IndexError):
            pass
    return text


def tr_label(text):
    """Translate a label coming from a service: keys are translated, anything else is data."""
    return tr(text) if text in S else text
