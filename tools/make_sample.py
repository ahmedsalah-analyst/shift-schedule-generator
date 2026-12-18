"""بيانات تجريبية وهمية: فريق بنفس حجم فريق حقيقي (14 ولد و15 بنت)، بورديات زي الحقيقية، وأرقام
مظبوطة لكل يوم، وطلبات فيها تعارضات مقصودة (عشان «اللي طلب الأول» يبان).

    python tools/make_sample.py [ملف.xlsx] [--lang ar|en] [--seed 4]

الملف بيتعمل من القالب نفسه (write_template) — فهو كمان مثال لشكل الملف اللي البرنامج بيستقبله.
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shift_scheduler.excel_io import write_template  # noqa: E402
from shift_scheduler.i18n import day_name  # noqa: E402
from shift_scheduler.model import DAYS  # noqa: E402

FIRST_M = ["أحمد", "محمد", "محمود", "عمر", "يوسف", "كريم", "مصطفى", "خالد", "طارق", "حسام", "ياسر", "شريف", "عمرو", "زياد"]
FIRST_F = ["سارة", "منى", "ياسمين", "نورا", "هبة", "دينا", "ريم", "آية", "مريم", "شيماء", "رنا", "إيمان", "نهى", "سلمى", "دعاء"]
LAST = ["السيد", "عبد الله", "منصور", "حسن", "إبراهيم", "فتحي", "سالم", "رضوان", "عثمان", "زكي", "النجار", "الشافعي"]
TEAMS = ["TL أ", "TL ب", "TL ج", "TL د"]
WEEK = ["08:00 - 15:00", "08:30 - 15:30", "09:00 - 16:00", "09:30 - 16:30", "10:00 - 17:00", "11:00 - 18:00",
        "15:00 - 22:00", "15:30 - 22:30", "16:00 - 23:00", "16:30 - 23:30", "17:00 - 00:00"]
FRIDAY = ["10:00 - 19:00", "12:00 - 21:00", "13:00 - 22:00"]
SHIFTS = WEEK + FRIDAY
FEMALE_OK = set(WEEK[:8]) | set(FRIDAY)                      # البنات مش بعد 22:30 (زي الجدول الحقيقي)
LEAVES = ["AL", "Sick", "Training"]
OFF = {"M": {"Sat": 2, "Sun": 2, "Mon": 2, "Tue": 1, "Wed": 1, "Thu": 2, "Fri": 4},   # 14
       "F": {"Sat": 2, "Sun": 2, "Mon": 2, "Tue": 2, "Wed": 1, "Thu": 1, "Fri": 5}}   # 15


def _spread(total: int, names: list, rng) -> dict:
    """يوزّع total على الورديات بحيث كل وردية ليها 1 على الأقل لو الأماكن كفاية."""
    out = {n: 0 for n in names}
    for k in range(total):
        out[names[k % len(names)] if k < len(names) else rng.choice(names)] += 1
    return out


def generate(path, lang: str = "ar", seed: int = 4, n_male: int = 14, n_female: int = 15):
    rng = random.Random(seed)
    write_template(path, n_male, n_female, lang, shifts=SHIFTS, leaves=LEAVES)
    wb = openpyxl.load_workbook(path)
    emp_ws, req_ws, rq_ws = wb.worksheets[0], wb.worksheets[1], wb.worksheets[2]
    people = []
    for n in range(n_male + n_female):
        g = "M" if n < n_male else "F"
        first = (FIRST_M if g == "M" else FIRST_F)[n if g == "M" else n - n_male]
        emp_id = str(3001 + n * 7)
        people.append((emp_id, g))
        emp_ws.cell(n + 2, 1, emp_id)
        emp_ws.cell(n + 2, 2, f"{first} {rng.choice(LAST)}")
        emp_ws.cell(n + 2, 4, TEAMS[n % len(TEAMS)])

    # الطلبات — بترتيب «اللي طلب الأول»، وفيها تعارضات مقصودة
    males = [p for p in people if p[1] == "M"]
    females = [p for p in people if p[1] == "F"]
    reqs = [(females[0][0], "Mon", "AL"), (males[2][0], "Sat", "17:00 - 00:00"), (males[5][0], "Sat", "17:00 - 00:00"),
            (males[2][0], "Sun", "OFF"), (males[2][0], "Wed", "OFF"), (females[3][0], "Tue", "09:00 - 16:00"),
            (females[4][0], "Tue", "09:00 - 16:00"), (females[5][0], "Tue", "09:00 - 16:00"), (males[7][0], "Thu", "Sick"),
            (females[6][0], "Fri", "OFF"), (females[7][0], "Fri", "OFF"), (males[1][0], "Mon", "08:00 - 15:00"),
            (females[8][0], "Wed", "Training"), (males[9][0], "Sun", "16:00 - 23:00"), (females[2][0], "Sat", "AL"),
            (females[2][0], "Sat", "08:00 - 15:00"), (males[11][0], "Fri", "13:00 - 22:00"), (females[10][0], "Thu", "10:00 - 17:00"),
            (males[3][0], "Tue", "OFF"), (males[4][0], "Tue", "OFF"), (females[12][0], "Sun", "11:00 - 18:00"),
            (males[0][0], "Wed", "AL"), (females[14][0], "Mon", "15:30 - 22:30")]
    leave_count = {}
    gender = dict(people)
    seen = set()
    for r, (emp, day, row) in enumerate(reqs, 2):
        rq_ws.cell(r, 2, emp)
        rq_ws.cell(r, 5, day_name(day, lang))
        rq_ws.cell(r, 6, row)
        if row in LEAVES and (emp, day) not in seen:
            key = (day, gender[emp])
            leave_count[key] = leave_count.get(key, 0) + 1
        seen.add((emp, day))

    # المطلوب: لكل يوم ونوع — الموظفين − الراحة − الإجازات، متوزّعين على الورديات المناسبة
    names = [req_ws.cell(r, 1).value for r in range(3, 3 + len(SHIFTS) + 1 + len(LEAVES))]
    row_of = {n: 3 + i for i, n in enumerate(names)}
    for k, d in enumerate(DAYS):
        for j, g in enumerate(("M", "F")):
            col = 3 + 2 * k + j
            count = n_male if g == "M" else n_female
            off = OFF[g][d]
            req_ws.cell(row_of["OFF"], col, off)
            work = count - off - leave_count.get((d, g), 0)
            pool = [s for s in (FRIDAY if d == "Fri" else WEEK) if g == "M" or s in FEMALE_OK]
            if g == "M":
                pool = pool[2:] if d != "Fri" else pool         # الولاد أكتر في الورديات المتأخرة
            for s, n in _spread(work, pool, rng).items():
                req_ws.cell(row_of[s], col, n)
    wb.save(path)
    return path


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    p = argparse.ArgumentParser(description="بيانات تجريبية وهمية لمولّد جدول الورديات")
    p.add_argument("out", nargs="?", default="sample_data/فريق_تجريبي.xlsx")
    p.add_argument("--lang", default="ar", choices=["ar", "en"])
    p.add_argument("--seed", type=int, default=4)
    a = p.parse_args(argv)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    generate(a.out, a.lang, a.seed)
    print(f"✓ {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
