"""الرسائل بالعربي والإنجليزي — المحرّك بيرجّع مفتاح + قيم، والواجهة وملف Excel بيعرضوها باللغة المختارة."""
from __future__ import annotations

LRM = "\u200e"                                     # علامة اتجاه (مش بتبان) — للأوقات جوه النص العربي

MESSAGES = {
    # ── مشاكل في البيانات (قبل التوزيع) ──
    "no_employees": ("مفيش موظفين", "There are no employees"),
    "bad_gender": ("الموظف {emp}: النوع «{value}» مش مفهوم (اكتب M أو F)", "Employee {emp}: gender «{value}» is unclear (use M or F)"),
    "dup_employee": ("الكود {emp} متكرر في قائمة الموظفين", "Employee ID {emp} appears more than once"),
    "no_shift_rows": ("مفيش ولا وردية في جدول المطلوب", "The requirements table has no shifts"),
    "no_off_row": ("مفيش صف للراحة الأسبوعية (OFF) في جدول المطلوب", "The requirements table has no weekly-off row"),
    "many_off_rows": ("فيه أكتر من صف راحة أسبوعية: {rows} — خلّي واحد بس", "More than one weekly-off row: {rows} — keep one"),
    "req_unknown_employee": ("طلب رقم {order}: الكود {emp} مش في قائمة الموظفين", "Request {order}: employee {emp} is not in the list"),
    "req_unknown_day": ("طلب رقم {order}: اليوم «{day}» مش مفهوم", "Request {order}: day «{day}» is not recognised"),
    "req_unknown_row": ("طلب رقم {order}: «{row}» مش في جدول المطلوب", "Request {order}: «{row}» is not in the requirements table"),
    "req_duplicate": ("طلب رقم {order}: نفس الموظف طلب نفس اليوم في طلب رقم {first} — اتاخد الأقدم",
                      "Request {order}: same employee and day as request {first} — the earlier one wins"),
    "day_unbalanced": ("{day} — {gender}: الموظفين {have} لكن المطلوب {need} ({diff})",
                       "{day} — {gender}: {have} employees but {need} needed ({diff})"),
    "off_week_unbalanced": ("الراحة الأسبوعية — {gender}: أماكن الراحة في الأسبوع {have} لكن لازم {need} (يوم لكل موظف)",
                            "Weekly off — {gender}: {have} off places in the week but {need} needed (one per employee)"),
    "infeasible": ("مقدرناش نعمل جدول بالأرقام دي — راجع جدول المطلوب", "No schedule fits these numbers — check the requirements"),
    # ── أسباب رفض طلب ──
    "full_by_earlier": ("«{row}» يوم {day} اتملت بطلبات أقدم", "«{row}» on {day} was filled by earlier requests"),
    "not_needed": ("«{row}» مش مطلوبة يوم {day} للنوع ده", "«{row}» is not needed on {day} for this gender"),
    "off_taken": ("الموظف خد راحته الأسبوعية يوم {other} بطلب أقدم", "The employee's weekly off is already on {other} (earlier request)"),
    "conflict": ("مينفعش مع الطلبات الأقدم وقواعد الجدول", "Not possible with earlier requests and the schedule rules"),
    "duplicate": ("طلب مكرر لنفس اليوم — اتاخد الأقدم", "Duplicate request for the same day — the earlier one was kept"),
    "invalid": ("الطلب فيه بيانات مش مفهومة", "The request has unclear data"),
    # ── عناوين ──
    "male": ("ذكور", "Male"), "female": ("إناث", "Female"),
    "shift": ("وردية", "Shift"), "off": ("راحة أسبوعية", "Weekly off"), "leave": ("إجازة", "Leave"),
    "granted": ("اتنفذ", "Granted"), "refused": ("متنفذش", "Not granted"),
}


def t(key: str, lang: str = "ar", **params) -> str:
    pair = MESSAGES.get(key)
    if pair is None:
        return key
    text = pair[0 if lang == "ar" else 1]
    shown = dict(params)
    for k in ("day", "other"):                     # أكواد الأيام والنوع بتتعرض بالاسم
        if k in shown:
            shown[k] = day_name(shown[k], lang)
    if "gender" in shown:
        shown["gender"] = gender_name(shown["gender"], lang)
    if lang == "ar" and "row" in shown:                # «08:00 - 15:00» جوه جملة عربي تفضل بنفس الترتيب
        shown["row"] = LRM + str(shown["row"]) + LRM
    try:
        return text.format(**shown)
    except (KeyError, IndexError):
        return text


def gender_name(g: str, lang: str = "ar") -> str:
    return t("male" if g == "M" else "female", lang)


def day_name(day: str, lang: str = "ar") -> str:
    from .model import DAY_NAMES, DAYS
    return DAY_NAMES[lang][DAYS.index(day)] if day in DAYS else day
