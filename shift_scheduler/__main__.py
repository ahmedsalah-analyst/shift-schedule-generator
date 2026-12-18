"""سطر الأوامر (من غير الواجهة):

    python -m shift_scheduler build <ملف.xlsx> [--employees شيت] [--required شيت] [--requests شيت]
                                     [-o الجدول.xlsx] [--lang ar|en] [--seed 0] [--off 1]
    python -m shift_scheduler template -m 14 -f 15 [-o قالب.xlsx] [--lang ar|en]
"""
import argparse
import sys
from pathlib import Path

from .excel_io import ExcelError, guess_sheets, read_problem, write_schedule, write_template
from .i18n import t
from .solve import ScheduleError, solve
from .validate import WARNING, validate


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(prog="shift_scheduler", description="مولّد جدول الورديات")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="اعمل الجدول من ملف Excel")
    b.add_argument("file")
    b.add_argument("--employees")
    b.add_argument("--required")
    b.add_argument("--requests")
    b.add_argument("-o", "--output")
    b.add_argument("--lang", default="ar", choices=["ar", "en"])
    b.add_argument("--seed", type=int, default=0)
    b.add_argument("--off", type=int, default=1, help="أيام الراحة في الأسبوع لكل موظف")
    tp = sub.add_parser("template", help="اعمل قالب Excel فاضي")
    tp.add_argument("-m", "--male", type=int, required=True)
    tp.add_argument("-f", "--female", type=int, required=True)
    tp.add_argument("-o", "--output", default="قالب الورديات.xlsx")
    tp.add_argument("--lang", default="ar", choices=["ar", "en"])
    a = ap.parse_args(argv)

    if a.cmd == "template":
        write_template(a.output, a.male, a.female, a.lang)
        print(f"✓ {a.output}")
        return 0
    try:
        g = guess_sheets(a.file)
        emp, req, rq = a.employees or g.get("employees"), a.required or g.get("required"), a.requests or g.get("requests")
        if not emp or not req:
            print("حدد شيت الموظفين وشيت المطلوب (--employees / --required)")
            return 2
        p, _notes = read_problem(a.file, emp, req, rq, a.off)
        for issue in validate(p):
            print(("⚠ " if issue.level == WARNING else "✗ ") + t(issue.code, a.lang, **issue.params))
        s = solve(p, seed=a.seed)
    except (ExcelError, FileNotFoundError) as e:
        print(f"✗ {e}")
        return 2
    except ScheduleError:
        return 1
    out = a.output or str(Path(a.file).with_name(Path(a.file).stem + " - الجدول.xlsx"))
    write_schedule(out, p, s, a.lang)
    granted = sum(r.granted for r in s.requests)
    if a.lang == "ar":
        print(f"✓ {len(p.employees)} موظف × 7 أيام — الطلبات: {granted} من {len(s.requests)} اتنفذت — {s.seconds} ث")
    else:
        print(f"✓ {len(p.employees)} employees × 7 days — {granted} of {len(s.requests)} requests granted — {s.seconds}s")
    print(f"  {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
