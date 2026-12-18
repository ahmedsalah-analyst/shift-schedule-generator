"""ملفات Excel: القراءة (ملفك القديم أو القالب الجديد)، والقالب الجاهز، وتصدير الجدول.

القراءة بتدوّر على العناوين مش على أماكن ثابتة:
  الموظفين: كود (SAP ID / ID / كود…)، الاسم، النوع (m/f، ذكر/أنثى…) — وأي عمود تاني بيطلع زي ما هو.
  المطلوب: صف العناوين فيه Sat_M، Sat_F … Fri_F؛ أول عمود اسم الصف؛ وعمود «النوع» اختياري
           (وردية / راحة أسبوعية / إجازة). لو مش موجود: اسم شكله ساعات أو مش معروف = وردية،
           OFF/راحة = راحة أسبوعية، AL/Sick/Training/إجازة… = إجازة.
  الطلبات: كود، يوم، الطلب — والترتيب = ترتيب الصفوف (أو «تاريخ الطلب» لو موجود).
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import openpyxl
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .i18n import day_name, gender_name, t
from .model import DAYS, GENDERS, LEAVE, OFF, SHIFT, Employee, Problem, Request, Row, Solution

# ── تطبيع النص للمقارنة ──
_AR = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي", "ـ": ""})


def _norm(v) -> str:
    return re.sub(r"[\s_\-./:]+", "", str(v or "").translate(_AR)).casefold()


ID_HEADS = {_norm(h) for h in ("SAP ID", "ID", "Employee ID", "Emp ID", "Code", "Employee Code", "كود", "الكود",
                                "كود الموظف", "رقم الموظف", "الرقم الوظيفي")}
NAME_HEADS = {_norm(h) for h in ("Name", "Agent Name", "Employee Name", "Full Name", "الاسم", "اسم الموظف")}
GENDER_HEADS = {_norm(h) for h in ("Gender", "Sex", "النوع", "الجنس")}
DAY_HEADS = {_norm(h) for h in ("Day", "اليوم")}
ROW_HEADS = {_norm(h) for h in ("Schedule", "Shift", "Request", "Requested", "الوردية", "الطلب", "المطلوب")}
DATE_HEADS = {_norm(h) for h in ("Request Date", "Date", "تاريخ الطلب", "التاريخ")}
NOTE_HEADS = {_norm(h) for h in ("Notes", "Note", "Comment", "Comments", "ملاحظات", "ملاحظة")}
KIND_HEADS = {_norm(h) for h in ("Type", "Kind", "النوع", "نوع الصف")}
MALE = {_norm(v) for v in ("m", "male", "man", "ذكر", "ذ", "ولد", "رجل")}
FEMALE = {_norm(v) for v in ("f", "female", "woman", "أنثى", "انثى", "ا", "بنت", "سيدة")}
KIND_WORDS = {SHIFT: {_norm(v) for v in ("shift", "وردية", "ورديه", "work")},
              OFF: {_norm(v) for v in ("off", "weekly off", "راحة أسبوعية", "راحه", "راحة", "اوف")},
              LEAVE: {_norm(v) for v in ("leave", "إجازة", "اجازه", "اجازة")}}
OFF_NAMES = {_norm(v) for v in ("off", "dayoff", "weekly off", "rest", "راحة", "راحه", "اوف", "أوف", "راحة أسبوعية")}
LEAVE_HINTS = ("al", "annual", "sick", "training", "leave", "vacation", "casual", "emergency", "maternity",
               "اجازه", "اجازة", "مرضي", "سنوي", "عارض", "تدريب", "مامور", "رسمي")
_DAY_HEAD = re.compile(r"^(sat|sun|mon|tue|wed|thu|fri)[a-z]*[\s_\-]*(m|f)$", re.I)
DAY_ALIASES = {}
for code, ar, en in zip(DAYS, ("السبت", "الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة"),
                        ("Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday")):
    for v in (code, ar, en, ar.replace("ال", "", 1), en[:3]):
        DAY_ALIASES[_norm(v)] = code
DAY_ALIASES[_norm("الاتنين")] = "Mon"
DAY_ALIASES[_norm("الاربع")] = "Wed"


class ExcelError(ValueError):
    pass


def _text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def sheet_names(path) -> list:
    wb = openpyxl.load_workbook(path, read_only=True)
    try:
        return list(wb.sheetnames)
    finally:
        wb.close()


def _rows(path, sheet) -> list:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        if sheet not in wb.sheetnames:
            raise ExcelError(f"الشيت «{sheet}» مش موجود في الملف")
        return [list(r) for r in wb[sheet].iter_rows(values_only=True)]
    finally:
        wb.close()


def _find_header(rows, needs: list, scan: int = 15):
    """(رقم صف العناوين، {مفتاح: عمود}) — أول صف فيه كل المجموعات المطلوبة."""
    for i, row in enumerate(rows[:scan]):
        cols = {}
        for c, v in enumerate(row):
            n = _norm(v)
            for key, heads in needs:
                if n in heads and key not in cols:
                    cols[key] = c
        if all(k in cols for k, _ in needs[:2]):
            return i, cols
    return None, {}


# ── أدوار الشيتات (عشان البرنامج يقترحها) ──
def guess_sheets(path) -> dict:
    """{employees/required/requests: اسم الشيت} — حسب العناوين اللي فيه."""
    out = {}
    for name in sheet_names(path):
        rows = _rows(path, name)[:15]
        if "required" not in out and any(sum(1 for v in r if _DAY_HEAD.match(_text(v))) >= 7 for r in rows):
            out["required"] = name
            continue
        i, cols = _find_header(rows, [("id", ID_HEADS), ("day", DAY_HEADS), ("row", ROW_HEADS)])
        if i is not None and "row" in cols and "requests" not in out:
            out["requests"] = name
            continue
        i, cols = _find_header(rows, [("id", ID_HEADS), ("gender", GENDER_HEADS), ("name", NAME_HEADS)])
        if i is not None and "employees" not in out:
            out["employees"] = name
    return out


# ── القراءة ──
def read_employees(path, sheet) -> tuple[list, list]:
    rows = _rows(path, sheet)
    i, cols = _find_header(rows, [("id", ID_HEADS), ("gender", GENDER_HEADS), ("name", NAME_HEADS)])
    if i is None:
        raise ExcelError(f"شيت «{sheet}»: مفيش صف عناوين فيه كود الموظف والنوع")
    head = rows[i]
    skip = {cols["id"], cols["gender"], cols.get("name", -1)}
    extra_cols = [(c, _text(h)) for c, h in enumerate(head)
                  if c not in skip and _text(h) and _norm(h) not in DAY_ALIASES]
    out, notes = [], []
    for r in rows[i + 1:]:
        emp_id = _text(r[cols["id"]]) if cols["id"] < len(r) else ""
        if not emp_id:
            continue
        raw = _norm(r[cols["gender"]]) if cols["gender"] < len(r) else ""
        g = "M" if raw in MALE else "F" if raw in FEMALE else (_text(r[cols["gender"]]) or "?")
        name = _text(r[cols["name"]]) if "name" in cols and cols["name"] < len(r) else ""
        extra = {h: r[c] for c, h in extra_cols if c < len(r) and r[c] is not None}
        out.append(Employee(emp_id, name, g, extra))
    return out, notes


def guess_kind(name: str) -> str:
    n = _norm(name)
    if n in OFF_NAMES:
        return OFF
    if any(n == _norm(h) or n.startswith(_norm(h)) for h in LEAVE_HINTS):
        return LEAVE
    return SHIFT


def read_required(path, sheet) -> tuple[list, dict, list]:
    """(الصفوف، {(الصف، اليوم، النوع): عدد}، ملاحظات)."""
    rows = _rows(path, sheet)
    hi = next((i for i, r in enumerate(rows[:20]) if sum(1 for v in r if _DAY_HEAD.match(_text(v))) >= 7), None)
    if hi is None:
        raise ExcelError(f"شيت «{sheet}»: مفيش صف عناوين فيه Sat_M و Sat_F … لحد Fri_F")
    head = rows[hi]
    day_cols = {}
    for c, v in enumerate(head):
        m = _DAY_HEAD.match(_text(v))
        if m:
            day = DAY_ALIASES.get(_norm(m.group(1)), m.group(1).title()[:3])
            day_cols[(day, m.group(2).upper())] = c
    first_day = min(day_cols.values())
    above = rows[hi - 1] if hi > 0 else []                  # القالب: عناوين على صفين (أسماء الأيام فوق)
    kind_col = next((c for c, v in enumerate(list(head[:first_day]) + [None] * first_day)
                     if c < first_day and (_norm(v) in KIND_HEADS
                                           or (c < len(above) and _norm(above[c]) in KIND_HEADS))), None)
    name_col = 0 if kind_col != 0 else 1
    out_rows, required, notes = [], {}, []
    for r in rows[hi + 1:]:
        name = _text(r[name_col]) if name_col < len(r) else ""
        if not name:
            continue
        if _norm(name) in {_norm(x) for x in ("المتبقي", "Remaining", "عدد الموظفين", "Employees", "الإجمالي", "Total")}:
            continue
        kind = None
        if kind_col is not None and kind_col < len(r):
            kw = _norm(r[kind_col])
            kind = next((k for k, words in KIND_WORDS.items() if kw in words), None)
        if kind is None:
            kind = guess_kind(name)
            if kind_col is None:
                notes.append(("guessed_kind", name, kind))
        out_rows.append(Row(name, kind))
        for (day, g), c in day_cols.items():
            v = r[c] if c < len(r) else None
            try:
                n = int(float(v)) if v not in (None, "") else 0
            except (TypeError, ValueError):
                n = 0
            if kind != LEAVE and n:
                required[(name, day, g)] = n
    return out_rows, required, notes


def read_requests(path, sheet, row_names) -> list:
    rows = _rows(path, sheet)
    i, cols = _find_header(rows, [("id", ID_HEADS), ("day", DAY_HEADS), ("row", ROW_HEADS), ("date", DATE_HEADS),
                                   ("note", NOTE_HEADS)])
    if i is None or "row" not in cols:
        raise ExcelError(f"شيت «{sheet}»: مفيش صف عناوين فيه كود الموظف واليوم والطلب")
    exact = {n: n for n in row_names}
    loose = {_norm(n): n for n in row_names}
    reqs = []
    for pos, r in enumerate(rows[i + 1:], 1):
        emp = _text(r[cols["id"]]) if cols["id"] < len(r) else ""
        if not emp:
            continue
        day_raw = _text(r[cols["day"]]) if cols["day"] < len(r) else ""
        row_raw = _text(r[cols["row"]]) if cols["row"] < len(r) else ""
        when = r[cols["date"]] if "date" in cols and cols["date"] < len(r) else None
        note = _text(r[cols["note"]]) if "note" in cols and cols["note"] < len(r) else ""
        reqs.append((when if isinstance(when, (dt.datetime, dt.date)) else None, pos,
                     emp, DAY_ALIASES.get(_norm(day_raw), day_raw), exact.get(row_raw) or loose.get(_norm(row_raw), row_raw),
                     note))
    if reqs and all(w is not None for w, *_ in reqs):
        reqs.sort(key=lambda x: (x[0], x[1]))          # «اللي طلب الأول» بتاريخ الطلب لو موجود
    return [Request(n, emp, day, row, note) for n, (_w, _p, emp, day, row, note) in enumerate(reqs, 1)]


def read_problem(path, employees_sheet, required_sheet, requests_sheet=None, off_per_week=1):
    """(Problem، ملاحظات) — الملاحظات زي الأنواع اللي اتخمّنت."""
    emps, notes = read_employees(path, employees_sheet)
    rows, required, n2 = read_required(path, required_sheet)
    reqs = read_requests(path, requests_sheet, [r.name for r in rows]) if requests_sheet else []
    return Problem(emps, rows, required, reqs, off_per_week), notes + n2


# ── الشكل ──
_THIN = Side(style="thin", color="C9D2DC")
_BOX = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
_HEAD = PatternFill("solid", fgColor="2F4A6D")
_SUB = PatternFill("solid", fgColor="DCE6F1")
FILLS = {OFF: PatternFill("solid", fgColor="E3E5E8"), LEAVE: PatternFill("solid", fgColor="FCE8C8"),
         "requested": PatternFill("solid", fgColor="D8F0DD"), "bad": PatternFill("solid", fgColor="F8D0D0"),
         "ok": PatternFill("solid", fgColor="DDF2E3")}
_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _head(cell, text, fill=_HEAD, white=True):
    cell.value = text
    cell.fill = fill
    cell.font = Font(bold=True, color="FFFFFF" if white else "1F2A37")
    cell.alignment = _CENTER
    cell.border = _BOX


_LTR_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True, readingOrder=1)
_ARABIC = re.compile(r"[\u0600-\u06FF]")


def _box(cell, value=None, fill=None, bold=False):
    if value is not None:
        cell.value = value
    cell.border = _BOX
    v = cell.value
    times = isinstance(v, str) and any(ch.isdigit() for ch in v) and not _ARABIC.search(v)
    cell.alignment = _LTR_CENTER if times else _CENTER       # «08:00 - 15:00» تفضل بالترتيب ده في الشيت العربي
    if fill:
        cell.fill = fill
    if bold:
        cell.font = Font(bold=True)


L = {  # عناوين الملفات
    "employees": ("الموظفين", "Employees"), "required": ("المطلوب", "Required"), "requests": ("الطلبات", "Requests"),
    "schedule": ("الجدول", "Schedule"), "coverage": ("التغطية", "Coverage"),
    "id": ("الكود", "ID"), "name": ("الاسم", "Name"), "gender": ("النوع", "Gender"), "team": ("الفريق", "Team"),
    "row": ("الوردية / الإجازة", "Shift / leave"), "kind": ("النوع", "Type"), "order": ("الترتيب", "Order"),
    "day": ("اليوم", "Day"), "request": ("الطلب", "Request"), "status": ("الحالة", "Status"),
    "reason": ("السبب", "Reason"), "note": ("ملاحظات", "Notes"), "remaining": ("المتبقي", "Remaining"),
    "need_got": ("المطلوب / الموجود", "Needed / placed"), "req_kind": ("نوع الطلب", "Request type"),
    "count": ("عدد الموظفين", "Employees"),
}
KIND_LABEL = {SHIFT: ("وردية", "Shift"), OFF: ("راحة أسبوعية", "Weekly off"), LEAVE: ("إجازة", "Leave")}


def _l(key, lang):
    return L[key][0 if lang == "ar" else 1]


# ── القالب الجاهز ──
def write_template(path, n_male: int, n_female: int, lang: str = "ar", shifts=None, leaves=None, off_name="OFF"):
    """ملف Excel جاهز بالتنسيق: الموظفين (n_male + n_female)، والمطلوب بعدّاد «المتبقي» لكل يوم، والطلبات."""
    shifts = shifts or ["08:00 - 16:00", "16:00 - 00:00"]
    leaves = leaves or ["AL", "Sick"]
    i = 0 if lang == "ar" else 1
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = _l("employees", lang)
    ws.sheet_view.rightToLeft = lang == "ar"
    for c, key in enumerate(("id", "name", "gender", "team"), 1):
        _head(ws.cell(1, c), _l(key, lang))
    total = n_male + n_female
    for n in range(total):
        r = n + 2
        _box(ws.cell(r, 1), n + 1)
        _box(ws.cell(r, 2))
        _box(ws.cell(r, 3), "M" if n < n_male else "F")
        _box(ws.cell(r, 4))
    dv = DataValidation(type="list", formula1='"M,F"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(f"C2:C{max(2, total + 1)}")
    for col, w in zip("ABCD", (12, 30, 10, 16)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"

    rq = wb.create_sheet(_l("required", lang))
    rq.sheet_view.rightToLeft = lang == "ar"
    _head(rq.cell(1, 1), _l("row", lang))
    _head(rq.cell(1, 2), _l("kind", lang))
    rq.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    rq.merge_cells(start_row=1, start_column=2, end_row=2, end_column=2)
    for k, d in enumerate(DAYS):
        c = 3 + 2 * k
        _head(rq.cell(1, c), day_name(d, lang))
        rq.merge_cells(start_row=1, start_column=c, end_row=1, end_column=c + 1)
        for j, g in enumerate(GENDERS):
            _head(rq.cell(2, c + j), f"{d}_{g}", fill=_SUB, white=False)
    names = [(s, SHIFT) for s in shifts] + [(off_name, OFF)] + [(lv, LEAVE) for lv in leaves]
    first, last = 3, 3 + len(names) - 1
    for n, (name, kind) in enumerate(names):
        r = first + n
        _box(rq.cell(r, 1), name, bold=True)
        _box(rq.cell(r, 2), KIND_LABEL[kind][i])
        for c in range(3, 17):
            cell = rq.cell(r, c)
            if kind == LEAVE:
                _box(cell, fill=FILLS[LEAVE])
            else:
                _box(cell, 0)
    kinds = DataValidation(type="list", formula1='"' + ",".join(v[i] for v in KIND_LABEL.values()) + '"')
    rq.add_data_validation(kinds)
    kinds.add(f"B{first}:B{last + 20}")
    count_row, remain_row = last + 2, last + 3
    _head(rq.cell(count_row, 1), _l("count", lang), fill=_SUB, white=False)
    _head(rq.cell(remain_row, 1), _l("remaining", lang), fill=_SUB, white=False)
    rq_name = _l("requests", lang)
    leave_label = KIND_LABEL[LEAVE][i]
    for k, d in enumerate(DAYS):
        for j, g in enumerate(GENDERS):
            c = 3 + 2 * k + j
            col = get_column_letter(c)
            _box(rq.cell(count_row, c), f'=COUNTIF(\'{ws.title}\'!$C:$C,"{g}")', bold=True)
            work = (f'SUMIFS({col}{first}:{col}{last + 20},$B{first}:$B{last + 20},"<>{leave_label}")')
            leave = (f'COUNTIFS(\'{rq_name}\'!$D:$D,"{g}",\'{rq_name}\'!$E:$E,"{day_name(d, lang)}",'
                     f'\'{rq_name}\'!$G:$G,"{leave_label}")')
            _box(rq.cell(remain_row, c), f"={col}{count_row}-{work}-{leave}", bold=True)
    rng = f"C{remain_row}:P{remain_row}"
    rq.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=["0"], fill=FILLS["ok"]))
    rq.conditional_formatting.add(rng, CellIsRule(operator="notEqual", formula=["0"], fill=FILLS["bad"]))
    rq.column_dimensions["A"].width = 20
    rq.column_dimensions["B"].width = 14
    for c in range(3, 17):
        rq.column_dimensions[get_column_letter(c)].width = 7
    rq.freeze_panes = "C3"

    req = wb.create_sheet(rq_name)
    req.sheet_view.rightToLeft = lang == "ar"
    for c, key in enumerate(("order", "id", "name", "gender", "day", "request", "req_kind", "note"), 1):
        _head(req.cell(1, c), _l(key, lang))
    emp, reqs = ws.title, rq.title
    for r in range(2, 202):
        req.cell(r, 1, f'=IF(B{r}="","",ROW()-1)')
        req.cell(r, 3, f"=IFERROR(INDEX('{emp}'!$B:$B,MATCH(B{r},'{emp}'!$A:$A,0)),\"\")")
        req.cell(r, 4, f"=IFERROR(INDEX('{emp}'!$C:$C,MATCH(B{r},'{emp}'!$A:$A,0)),\"\")")
        req.cell(r, 7, f"=IFERROR(INDEX('{reqs}'!$B:$B,MATCH(F{r},'{reqs}'!$A:$A,0)),\"\")")
    days = DataValidation(type="list", formula1='"' + ",".join(day_name(d, lang) for d in DAYS) + '"')
    req.add_data_validation(days)
    days.add("E2:E201")
    rows_dv = DataValidation(type="list", formula1=f"='{reqs}'!$A${first}:$A${last + 20}")
    req.add_data_validation(rows_dv)
    rows_dv.add("F2:F201")
    for col, w in zip("ABCDEFGH", (9, 12, 26, 8, 12, 18, 14, 30)):
        req.column_dimensions[col].width = w
    req.freeze_panes = "A2"
    wb.active = 1
    wb.save(path)


def write_input(path, p: Problem, lang: str = "ar"):
    """يحفظ بيانات الفريق (الموظفين، والمطلوب، والطلبات) بشكل القالب نفسه — عشان تتفتح تاني."""
    shifts = [r.name for r in p.shift_rows]
    off = p.off_row.name if p.off_row else "OFF"
    leaves = [r.name for r in p.leave_rows]
    write_template(path, p.count("M"), p.count("F") + sum(e.gender not in GENDERS for e in p.employees), lang,
                   shifts=shifts or None, leaves=leaves, off_name=off)
    wb = openpyxl.load_workbook(path)
    emp_ws, req_ws, rq_ws = wb.worksheets
    extras = []
    for e in p.employees:
        extras += [k for k in e.extra if k not in extras]
    for c, h in enumerate(extras or [_l("team", lang)], 4):
        _head(emp_ws.cell(1, c), h)
    for r, e in enumerate(p.employees, 2):
        for c, v in enumerate([e.id, e.name, e.gender] + [e.extra.get(k) for k in extras], 1):
            _box(emp_ws.cell(r, c), v)
    order = shifts + [off] + leaves
    for n, name in enumerate(order):
        if p.row(name) and p.row(name).kind == LEAVE:
            continue
        for k, d in enumerate(DAYS):
            for j, g in enumerate(GENDERS):
                req_ws.cell(3 + n, 3 + 2 * k + j, p.need(name, d, g))
    for r, q in enumerate(sorted(p.requests, key=lambda x: x.order), 2):
        rq_ws.cell(r, 2, q.employee_id)
        rq_ws.cell(r, 5, day_name(q.day, lang))
        rq_ws.cell(r, 6, q.row)
        if q.note:
            rq_ws.cell(r, 8, q.note)
    wb.save(path)


# ── تصدير الجدول ──
def write_schedule(path, p: Problem, s: Solution, lang: str = "ar"):
    """3 شيتات: الجدول (الموظفين × الأيام)، والتغطية (المطلوب / الموجود)، والطلبات (اتنفذ ولا لأ وليه)."""
    kinds = {r.name: r.kind for r in p.rows}
    granted = {(rr.request.employee_id, rr.request.day): rr.request.order for rr in s.requests if rr.granted}
    extras = []
    for e in p.employees:
        for k in e.extra:
            if k not in extras:
                extras.append(k)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = _l("schedule", lang)
    ws.sheet_view.rightToLeft = lang == "ar"
    heads = [_l("id", lang), _l("name", lang), _l("gender", lang)] + extras + [day_name(d, lang) for d in DAYS]
    for c, h in enumerate(heads, 1):
        _head(ws.cell(1, c), h)
    first_day = 4 + len(extras)
    for r, e in enumerate(p.employees, 2):
        _box(ws.cell(r, 1), e.id)
        ws.cell(r, 2, e.name).border = _BOX
        _box(ws.cell(r, 3), gender_name(e.gender, lang))
        for k, key in enumerate(extras):
            ws.cell(r, 4 + k, e.extra.get(key)).border = _BOX
        for k, d in enumerate(DAYS):
            row = s.assignment.get((e.id, d), "")
            kind = kinds.get(row)
            fill = FILLS["requested"] if (e.id, d) in granted else FILLS.get(kind)
            _box(ws.cell(r, first_day + k), row, fill=fill)
    ws.freeze_panes = ws.cell(2, 4)
    for c in range(1, len(heads) + 1):
        ws.column_dimensions[get_column_letter(c)].width = 30 if c == 2 else 14 if c >= first_day else 12
    ws.auto_filter.ref = ws.dimensions

    cv = wb.create_sheet(_l("coverage", lang))
    cv.sheet_view.rightToLeft = lang == "ar"
    _head(cv.cell(1, 1), _l("row", lang))
    cv.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    for k, d in enumerate(DAYS):
        c = 2 + 2 * k
        _head(cv.cell(1, c), day_name(d, lang))
        cv.merge_cells(start_row=1, start_column=c, end_row=1, end_column=c + 1)
        for j, g in enumerate(GENDERS):
            _head(cv.cell(2, c + j), gender_name(g, lang), fill=_SUB, white=False)
    cov = s.coverage(p)
    for r, row in enumerate(p.rows, 3):
        _box(cv.cell(r, 1), row.name, bold=True, fill=FILLS.get(row.kind))
        for k, d in enumerate(DAYS):
            for j, g in enumerate(GENDERS):
                need, got = cov[(row.name, d, g)]
                cell = cv.cell(r, 2 + 2 * k + j)
                if need or got:
                    _box(cell, f"{got}/{need}" if row.kind != LEAVE else got,
                         fill=FILLS["ok"] if got == need else FILLS["bad"])
                else:
                    _box(cell)
    cv.column_dimensions["A"].width = 20
    for c in range(2, 16):
        cv.column_dimensions[get_column_letter(c)].width = 8
    cv.freeze_panes = "B3"

    rq = wb.create_sheet(_l("requests", lang))
    rq.sheet_view.rightToLeft = lang == "ar"
    for c, key in enumerate(("order", "id", "name", "day", "request", "status", "reason"), 1):
        _head(rq.cell(1, c), _l(key, lang))
    names = {e.id: e.name for e in p.employees}
    for r, rr in enumerate(s.requests, 2):
        q = rr.request
        vals = [q.order, q.employee_id, names.get(q.employee_id, ""), day_name(q.day, lang), q.row,
                t("granted" if rr.granted else "refused", lang),
                t(rr.reason, lang, **rr.params) if rr.reason else ""]
        for c, v in enumerate(vals, 1):
            _box(rq.cell(r, c), v, fill=FILLS["ok"] if rr.granted and c == 6 else FILLS["bad"] if c == 6 else None)
    for col, w in zip("ABCDEFG", (9, 12, 26, 12, 18, 12, 50)):
        rq.column_dimensions[col].width = w
    rq.freeze_panes = "A2"
    wb.save(path)


__all__ = ["sheet_names", "guess_sheets", "read_problem", "read_employees", "read_required", "read_requests",
           "write_template", "write_input", "write_schedule", "ExcelError", "guess_kind"]
