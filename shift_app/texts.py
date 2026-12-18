"""نصوص الواجهة بالعربي والإنجليزي (رسائل المحرّك نفسها في shift_scheduler.i18n)."""
from shift_scheduler.i18n import day_name, gender_name, t

UI = {
    "app": ("مولّد جدول الورديات", "Shift Schedule Generator"),
    # ── الشريط ──
    "new": ("فريق جديد", "New team"),
    "open": ("افتح Excel", "Open Excel"),
    "save": ("احفظ البيانات", "Save data"),
    "generate": ("اعمل الجدول", "Build schedule"),
    "again": ("نسخة تانية", "Another version"),
    "export": ("صدّر الجدول", "Export schedule"),
    "lang": ("English", "عربي"),
    # ── البداية ──
    "welcome": ("اعمل جدول الورديات الأسبوعي في ثواني", "Build the weekly shift schedule in seconds"),
    "welcome_sub": ("حدّد المطلوب في كل وردية لكل يوم (ذكور وإناث)، وضيف طلبات الموظفين،\n"
                    "والبرنامج يوزّع الكل — اللي طلب الأول ليه الأولوية، وكل موظف ياخد يوم راحة.",
                    "Set how many people each shift needs per day (male / female), add the staff requests,\n"
                    "and the app assigns everyone — earlier requests win, and everyone gets a weekly day off."),
    "sample": ("جرّب ببيانات تجريبية", "Try the sample team"),
    # ── التبويبات ──
    "tab_required": ("① المطلوب", "① Required"),
    "tab_employees": ("② الموظفين", "② Employees"),
    "tab_requests": ("③ الطلبات", "③ Requests"),
    "tab_result": ("④ الجدول", "④ Schedule"),
    "review": ("المراجعة", "Checks"),
    "all_good": ("✓ الأرقام مظبوطة — جاهز تعمل الجدول", "✓ The numbers balance — ready to build"),
    # ── الجداول ──
    "row": ("الوردية / الإجازة", "Shift / leave"),
    "kind": ("النوع", "Type"),
    "id": ("الكود", "ID"),
    "name": ("الاسم", "Name"),
    "gender": ("النوع", "Gender"),
    "day": ("اليوم", "Day"),
    "request": ("الطلب", "Request"),
    "note": ("ملاحظات", "Notes"),
    "status": ("الحالة", "Status"),
    "reason": ("السبب", "Reason"),
    "count_row": ("عدد الموظفين", "Employees"),
    "remaining": ("المتبقي", "Remaining"),
    "m_short": ("ذ", "M"), "f_short": ("إ", "F"),
    "add_shift": ("+ وردية", "+ Shift"),
    "add_leave": ("+ إجازة", "+ Leave"),
    "add_male": ("+ موظف", "+ Male"),
    "add_female": ("+ موظفة", "+ Female"),
    "add_req": ("+ طلب", "+ Request"),
    "delete": ("احذف", "Delete"),
    "up": ("▲ لفوق", "▲ Up"),
    "down": ("▼ لتحت", "▼ Down"),
    "team_counts": ("ذكور {m} · إناث {f} · الإجمالي {t}", "Male {m} · Female {f} · Total {t}"),
    "required_hint": ("اكتب العدد المطلوب في كل وردية لكل يوم. صف «المتبقي» لازم يبقى 0 في كل خانة. "
                      "خانات الإجازة بتتحسب لوحدها من الطلبات.",
                      "Type how many people each shift needs per day. «Remaining» must be 0 everywhere. "
                      "Leave cells are counted from the requests."),
    "requests_hint": ("الترتيب = الأولوية: الطلب اللي فوق اتطلب الأول. رتّب بـ «لفوق / لتحت».",
                      "Order = priority: the top request came first. Reorder with «Up / Down»."),
    # ── النتيجة ──
    "no_result": ("لسه مفيش جدول — املأ البيانات ودوس «اعمل الجدول».", "No schedule yet — fill in the data and press «Build schedule»."),
    "summary": ("✓ {n} موظف × 7 أيام — اتنفذ {g} من {r} طلب — {s} ث",
                "✓ {n} employees × 7 days — {g} of {r} requests granted — {s}s"),
    "manual_ok": ("✓ كل الورديات متغطية", "✓ Every shift is covered"),
    "manual_bad": ("⚠ التعديل اليدوي عمل {n} مشكلة (الخانات الحمرا)", "⚠ Manual edits caused {n} problem(s) (red cells)"),
    "stale": ("⚠ البيانات اتغيرت بعد آخر جدول — دوس «اعمل الجدول» تاني", "⚠ The data changed after the last build — press «Build schedule» again"),
    "legend": ("رمادي = راحة · برتقالي = إجازة · أخضر = طلب اتنفذ · غيّر أي خانة والتغطية تتحدّث",
               "Grey = day off · Amber = leave · Green = granted request · Change any cell and the coverage updates"),
    "coverage": ("التغطية (الموجود / المطلوب)", "Coverage (placed / needed)"),
    "solving": ("بيعمل الجدول…", "Building…"),
    "fix_first": ("صلّح المشاكل اللي في «المراجعة» الأول.", "Fix the problems listed under «Checks» first."),
    # ── فريق جديد ──
    "nt_title": ("فريق جديد", "New team"),
    "nt_male": ("عدد الذكور", "Male employees"),
    "nt_female": ("عدد الإناث", "Female employees"),
    "nt_shifts": ("الورديات (كل وردية في سطر)", "Shifts (one per line)"),
    "nt_off": ("اسم الراحة الأسبوعية", "Weekly day-off name"),
    "nt_leaves": ("أنواع الإجازات (كل نوع في سطر)", "Leave types (one per line)"),
    "nt_template": ("اعمل قالب Excel", "Create Excel template"),
    "nt_app": ("كمّل في البرنامج", "Continue in the app"),
    "nt_hint": ("القالب ملف Excel منسّق فيه عدّاد «المتبقي» بيتحدّث وانت بتكتب — املاه وافتحه هنا بعدين.",
                "The template is a formatted Excel file with a live «Remaining» counter — fill it in, then open it here."),
    # ── اختيار الشيتات ──
    "sh_title": ("اختار الشيتات", "Choose the sheets"),
    "sh_employees": ("شيت الموظفين", "Employees sheet"),
    "sh_required": ("شيت المطلوب", "Required sheet"),
    "sh_requests": ("شيت الطلبات", "Requests sheet"),
    "none": ("— مفيش —", "— none —"),
    "guessed_kind": ("«{name}» اتحسب {kind} (الملف مفيهوش عمود النوع) — غيّره من تبويب المطلوب لو غلط",
                     "«{name}» was treated as {kind} (the file has no type column) — change it in Required if wrong"),
    # ── رسائل ──
    "xlsx": ("ملفات Excel (*.xlsx)", "Excel files (*.xlsx)"),
    "error": ("حصلت مشكلة", "Something went wrong"),
    "open_failed": ("مقدرتش أقرا الملف:\n{e}", "Could not read the file:\n{e}"),
    "save_failed": ("مقدرتش أحفظ الملف (ممكن يكون مفتوح في Excel):\n{e}", "Could not save the file (is it open in Excel?):\n{e}"),
    "saved_open": ("اتحفظ:\n{p}\n\nتفتحه دلوقتي؟", "Saved:\n{p}\n\nOpen it now?"),
    "unsaved": ("فيه تعديلات مش محفوظة. تكمّل من غير ما تحفظ؟", "There are unsaved changes. Continue without saving?"),
    "schedule_file": ("الجدول", "schedule"),
    "data_file": ("بيانات الفريق", "team data"),
    "template_file": ("قالب الورديات", "shift template"),
}


class Lang:
    """اللغة الحالية — حاجة واحدة بيقرا منها كل الواجهة."""
    code = "ar"


def tr(key: str, **params) -> str:
    pair = UI.get(key)
    if pair is None:
        return t(key, Lang.code, **params)
    text = pair[0 if Lang.code == "ar" else 1]
    return text.format(**params) if params else text


def msg(code: str, **params) -> str:
    return t(code, Lang.code, **params)


def day(code: str) -> str:
    return day_name(code, Lang.code)


def gender(code: str) -> str:
    return gender_name(code, Lang.code)


def gender_short(code: str) -> str:
    return tr("m_short" if code == "M" else "f_short")
